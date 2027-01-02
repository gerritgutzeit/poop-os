from datetime import datetime, timezone

import pytest

from app.repository import Repository
from tests.conftest import FrozenClock, auth, event_body
from tests.test_friends import accounts, create  # noqa: F401

DOGS = "/api/v2/dogs"
HOST = DOGS + "/main"
FIELDS = {
    "count_today",
    "count_7d",
    "count_30d",
    "count_total",
    "timezone",
    "server_time",
    "last_poop",
}


def add(client, when, path=HOST, headers=None):
    body = event_body(occurred_at=when)
    r = client.post(path + "/events", json=body, headers=headers)
    assert r.status_code == 201
    return body["id"]


def test_days_are_ordered_and_zero_filled(accounts):
    local, _, _ = accounts
    empty = local.get(HOST + "/stats").json()
    assert empty["stats"]["last_poop"] is None
    assert [d["count"] for d in empty["days"]] == [0] * 30
    add(local, "2026-11-17T08:30:00Z")
    add(local, "2026-11-16T23:30:00Z")  # 00:30 on the 17th in Berlin
    add(local, "2026-11-16T22:30:00Z")
    add(local, "2026-11-11T12:00:00Z")
    add(local, "2026-09-01T12:00:00Z")
    result = local.get(HOST + "/stats?days=7").json()
    assert result["days"] == [
        {"date": "2026-11-11", "count": 1},
        {"date": "2026-11-12", "count": 0},
        {"date": "2026-11-13", "count": 0},
        {"date": "2026-11-14", "count": 0},
        {"date": "2026-11-15", "count": 0},
        {"date": "2026-11-16", "count": 1},
        {"date": "2026-11-17", "count": 2},
    ]
    stats = result["stats"]
    assert (stats["count_today"], stats["count_7d"]) == (2, 4)
    assert (stats["count_30d"], stats["count_total"]) == (4, 5)
    quarter = local.get(HOST + "/stats?days=90").json()["days"]
    assert len(quarter) == 90 and sum(d["count"] for d in quarter) == 5
    assert local.get(HOST + "/stats?days=1").json()["days"] == result["days"][-1:]


@pytest.mark.parametrize("days", ["0", "91", "-1", "1.5", "week", ""])
def test_days_out_of_range(accounts, days):
    local, _, _ = accounts
    assert local.get(HOST + "/stats?days=" + days).status_code == 400


@pytest.mark.parametrize(
    "now,entries,expected",
    [
        (  # 23 hours, clocks go forward on 29 March
            datetime(2026, 3, 30, 12, tzinfo=timezone.utc),
            [
                "2026-03-28T22:59:59Z",
                "2026-03-28T23:00:00Z",
                "2026-03-29T21:59:59Z",
                "2026-03-29T22:00:00Z",
            ],
            [("2026-03-28", 1), ("2026-03-29", 2), ("2026-03-30", 1)],
        ),
        (  # 25 hours, clocks go back on 25 October
            datetime(2026, 10, 26, 12, tzinfo=timezone.utc),
            [
                "2026-10-24T21:59:59Z",
                "2026-10-24T22:00:00Z",
                "2026-10-25T22:59:59Z",
                "2026-10-25T23:00:00Z",
            ],
            [("2026-10-24", 1), ("2026-10-25", 2), ("2026-10-26", 1)],
        ),
    ],
)
def test_clock_changes(accounts, now, entries, expected):
    local, _, sync = accounts
    sync.root.clock = FrozenClock(now)
    for when in entries:
        add(local, when)
    days = local.get(HOST + "/stats?days=3").json()["days"]
    assert [(d["date"], d["count"]) for d in days] == expected


def test_same_access_as_data(accounts):
    local, guest, _ = accounts

    def grant(access):
        body = {"name": "G", "access": access}
        return local.post(HOST + "/grants", json=body).json()

    grants = {access: grant(access) for access in ("stats", "own", "all")}
    add(local, "2026-11-17T10:00:00Z")
    mine = add(guest, "2026-11-17T08:00:00Z", headers=auth(grants["own"]["reader"]))
    expected = {"stats": 2, "own": 1, "all": 2}
    for access, total in expected.items():
        headers = auth(grants[access]["reader"])
        result = guest.get(HOST + "/stats?days=2", headers=headers).json()
        assert set(result) == {"stats", "days"}
        assert set(result["stats"]) == FIELDS
        assert result["stats"] == guest.get(HOST + "/data", headers=headers).json()["stats"]
        assert result["stats"]["count_total"] == total
        assert [d["count"] for d in result["days"]] == [0, total]
        last = result["stats"]["last_poop"]
        assert (last is None) == (access == "stats")
        if access == "own":
            assert last["id"] == mine
    assert "revision" in local.get(HOST + "/stats").json()["stats"]
    for access in ("own", "all"):
        writer = auth(grants[access]["writer"])
        assert guest.get(HOST + "/stats", headers=writer).status_code == 403
    assert guest.get(HOST + "/stats").status_code == 401


def test_read_key_is_limited_to_its_dog(accounts):
    local, guest, _ = accounts
    friend = create(local, share_main=True)
    path = DOGS + "/" + friend["dog"]
    add(local, "2026-11-17T08:00:00Z")
    read, key = auth(friend["api_reader"]), auth(friend["reader"])
    assert guest.get(path + "/stats", headers=read).json()["stats"]["count_total"] == 0
    assert guest.get(HOST + "/stats", headers=read).status_code == 403
    assert guest.get(HOST + "/stats", headers=key).json()["stats"]["count_total"] == 1


def test_journal_is_not_loaded(accounts, monkeypatch):
    local, _, _ = accounts
    add(local, "2026-11-17T08:00:00Z")

    def refuse(self):
        raise AssertionError("journal loaded")

    monkeypatch.setattr(Repository, "list_all_chronological", refuse)
    assert local.get(HOST + "/stats").json()["stats"]["count_total"] == 1

<!-- Generated from the in-app reference. Run node --experimental-strip-types docs/api/generate.mjs -->

[← POOP/OS](../../README.md) · [Deutsch](README.de.md)

# POOP/OS · Guest API v2

Use your dog's journal in your own apps. The key from your invitation is all you need for your first request.

Open `/api-docs` on your guest site for interactive cURL, Python and Node.js examples. This guide uses synthetic data and abbreviated responses.

<a id="start"></a>

## Quickstart

**1. Find your profile.** Replace the sample domain with the HTTPS guest address from your invitation. In Bash, enter the read key at the hidden prompt.

```bash
BASE="https://dogs.example.org/api/v2"
read -rs -p "Token: " TOKEN && echo
curl -fsS -H "Authorization: Bearer $TOKEN" "$BASE/profiles"
```

**2. Read the five latest entries.** Set `DOG` to the matching `id` from `dogs`. For `access: stats`, use [Stats & data](#data) instead.

```bash
DOG="a61b0f31be1943f0985454b23540d002"
curl -fsS -H "Authorization: Bearer $TOKEN" "$BASE/dogs/$DOG/events?limit=5&offset=0"
unset TOKEN
```

## Endpoints

[Authentication](#auth) · [Errors](#errors) · Base for all paths `/api/v2`

| Group | HTTP | Reference |
| --- | --- | --- |
| Dog profiles | `GET /profiles` | [List profiles](#profiles) |
| Dog profiles | `POST /dogs` | [Create dog](#dog-create) |
| Dog profiles | `PATCH /dogs/{dog}` | [Rename dog](#rename) |
| Journal | `GET /dogs/{dog}/events` | [Recent entries](#events) |
| Journal | `GET /dogs/{dog}/data` | [Stats & data](#data) |
| Journal | `GET /dogs/{dog}/stats` | [Daily stats](#stats) |
| Journal | `POST /dogs/{dog}/events` | [Create entry](#add) |
| Journal | `PATCH /dogs/{dog}/events/{id}` | [Edit entry](#edit) |
| Journal | `DELETE /dogs/{dog}/events/{id}` | [Delete entry](#delete) |
| Devices | `GET /dogs/{dog}/devices` | [List devices](#devices) |
| Devices | `POST /dogs/{dog}/devices` | [Pair device](#issue) |
| Devices | `DELETE /dogs/{dog}/devices/{device}` | [Revoke device](#revoke) |
| Devices | `POST /quick-log/pair` | [Redeem code](#pair) |
| Devices | `POST /quick-log/events` | [Send queue](#upload) |

<a id="auth"></a>

## Authentication

Send one key per request in the Authorization header. Use HTTPS and keep keys out of links, screenshots and logs.

> Renewing guest access invalidates its devices and read key. The read key can also be replaced separately.

| Field | Type | Description |
| --- | --- | --- |
| `Guest` | `Bearer` | Login and actions according to the grant. Managed dogs allow editing all their entries. |
| `Read` | `r1_…` | Only GET profiles, data, stats and events for the managed dog. No devices, extra dogs or changes. |
| `Write` | `Bearer` | Optional write key on a standard grant. Only POST to /dogs/{dog}/events. |
| `Pairing` | `p1_…` | Single use at /quick-log/pair. Normally 10 minutes, up to 24 hours in a personalised file. |
| `Device` | `d1_…` | Only sends logs to /quick-log/events. |

[↑ Quickstart](#start)

<a id="profiles"></a>

## List profiles

`GET /profiles` · Guest or read key

List the dogs and permissions visible to this key.

| Field | Type | Description |
| --- | --- | --- |
| `dogs[].id` | `string` | Stable dog ID for subsequent requests. |
| `access` | `string` | stats for totals, own for your contributions, all for the full journal. |
| `editor` | `boolean` | May log and edit own contributions. |
| `managed` | `boolean` | May rename this profile and edit all its entries. |
| `dog_limit` | `integer` | Maximum number of guest-created dogs. |

**Response** · `200`

```json
{
  "dogs": [
    {
      "id": "a61b0f31be1943f0985454b23540d002",
      "name": "Bruno",
      "access": "all",
      "editor": true,
      "managed": true
    }
  ],
  "guest": true,
  "manager": false,
  "dog_limit": 0,
  "timezone": "Europe/Berlin"
}
```

[↑ Quickstart](#start)

<a id="dog-create"></a>

## Create dog

`POST /dogs` · Guest key with spare quota

Create a managed profile if your host allows extra dogs.

| Field | Type | Description |
| --- | --- | --- |
| `name` | `string` | 1 to 48 characters after trimming spaces. |

**Request** · `application/json`

```json
{
  "name": "Bruno"
}
```

**Response** · `200`

```json
{
  "id": "a61b0f31be1943f0985454b23540d002"
}
```

[↑ Quickstart](#start)

<a id="rename"></a>

## Rename dog

`PATCH /dogs/{dog}` · Guest key for a managed dog

Change the name while keeping the same ID.

| Field | Type | Description |
| --- | --- | --- |
| `name` | `string` | 1 to 48 characters after trimming spaces. |

**Request** · `application/json`

```json
{
  "name": "Bruno"
}
```

**Response** · `204`

[↑ Quickstart](#start)

<a id="events"></a>

## Recent entries

`GET /dogs/{dog}/events` · Guest or read key

Fetch individual logs with a time and, if known, a location, newest first. For totals-only grants use /stats.

| Field | Type | Description |
| --- | --- | --- |
| `limit` | `integer` | 1 to 100 entries per page. Defaults to 10. |
| `offset` | `integer` | Number of records to skip. Starts at 0. |
| `next_offset` | `integer?` | Use as the next offset. A null value means no more pages. |
| `events[]` | `array` | Each log records a time and point. latitude and longitude are null when the place is unknown. Full walk routes are not recorded. |

**Response** · `200`

```json
{
  "events": [
    {
      "id": "c5df35c7-b643-44e1-b738-a93d24e50b15",
      "latitude": 53.55,
      "longitude": 10.01,
      "occurred_at": "2026-11-17T08:30:00Z",
      "source": "manual",
      "accuracy_m": null,
      "created_at": "2026-11-17T08:30:25Z",
      "updated_at": "2026-11-17T08:30:25Z"
    }
  ],
  "next_offset": null
}
```

[↑ Quickstart](#start)

<a id="data"></a>

## Stats & data

`GET /dogs/{dog}/data` · Guest or read key

Return all visible entries, statistics and access rights for this dog.

| Field | Type | Description |
| --- | --- | --- |
| `stats` | `object` | Today, 7 and 30 calendar days in the specified time zone, plus the total. |
| `stats.last_poop` | `object?` | Latest entry or null when empty or limited to totals. |
| `events[].editable` | `boolean` | When true, you can edit or delete the event. |

**Response** · `200`

```json
{
  "stats": {
    "count_today": 1,
    "count_7d": 1,
    "count_30d": 1,
    "count_total": 1,
    "timezone": "Europe/Berlin",
    "last_poop": {
      "id": "c5df35c7-b643-44e1-b738-a93d24e50b15",
      "latitude": 53.55,
      "longitude": 10.01,
      "occurred_at": "2026-11-17T08:30:00Z",
      "source": "manual",
      "accuracy_m": null,
      "created_at": "2026-11-17T08:30:25Z",
      "updated_at": "2026-11-17T08:30:25Z"
    }
  },
  "rights": {
    "editor": true,
    "access": "all",
    "dog_limit": 0
  },
  "events": [
    {
      "id": "c5df35c7-b643-44e1-b738-a93d24e50b15",
      "latitude": 53.55,
      "longitude": 10.01,
      "occurred_at": "2026-11-17T08:30:00Z",
      "source": "manual",
      "accuracy_m": null,
      "created_at": "2026-11-17T08:30:25Z",
      "updated_at": "2026-11-17T08:30:25Z",
      "editable": true
    }
  ]
}
```

[↑ Quickstart](#start)

<a id="stats"></a>

## Daily stats

`GET /dogs/{dog}/stats` · Guest or read key

Return totals and a count per calendar day without transferring the journal. Suited to dashboards and regular polling.

| Field | Type | Description |
| --- | --- | --- |
| `days` | `integer` | 1 to 90 days including today. Defaults to 30. |
| `stats` | `object` | The same totals as /data. With access own, only your own entries count. |
| `stats.last_poop` | `object?` | Latest entry or null when empty or limited to totals. |
| `days[].date` | `YYYY-MM-DD` | Calendar day in the specified time zone. Oldest first, today last. |
| `days[].count` | `integer` | Number of entries. Days without any are 0. |

**Response** · `200`

```json
{
  "stats": {
    "count_today": 1,
    "count_7d": 1,
    "count_30d": 1,
    "count_total": 1,
    "timezone": "Europe/Berlin",
    "server_time": "2026-11-17T12:00:00Z",
    "last_poop": {
      "id": "c5df35c7-b643-44e1-b738-a93d24e50b15",
      "latitude": 53.55,
      "longitude": 10.01,
      "occurred_at": "2026-11-17T08:30:00Z",
      "source": "manual",
      "accuracy_m": null,
      "created_at": "2026-11-17T08:30:25Z",
      "updated_at": "2026-11-17T08:30:25Z"
    }
  },
  "days": [
    {
      "date": "2026-11-16",
      "count": 0
    },
    {
      "date": "2026-11-17",
      "count": 1
    }
  ]
}
```

[↑ Quickstart](#start)

<a id="add"></a>

## Create entry

`POST /dogs/{dog}/events` · Guest with write access or write key

Log a timestamp with or without a location. Use a new UUID for each new entry. If the place is unknown, omit both coordinates and accuracy_m or send them as null.

> 201 created, 200 identical retry, 409 conflicting ID. A single coordinate or accuracy_m without a location returns 400. Replace sample data before sending.

| Field | Type | Description |
| --- | --- | --- |
| `id` | `UUID` | Reuse the ID for retries. |
| `latitude` | `number?` | Latitude from −90 to 90. |
| `longitude` | `number?` | Longitude from −180 to 180. |
| `accuracy_m` | `number?` | Optional accuracy in metres, at least 0. |
| `occurred_at` | `ISO 8601` | Time with zone offset. Responses use UTC. |
| `source` | `string` | manual / ios_shortcut |

**Request** · `application/json`

```json
{
  "id": "c5df35c7-b643-44e1-b738-a93d24e50b15",
  "latitude": 53.55,
  "longitude": 10.01,
  "occurred_at": "2026-11-17T08:30:00Z",
  "source": "manual"
}
```

**Response** · `201`

```json
{
  "status": "created",
  "id": "c5df35c7-b643-44e1-b738-a93d24e50b15"
}
```

[↑ Quickstart](#start)

<a id="edit"></a>

## Edit entry

`PATCH /dogs/{dog}/events/{id}` · Guest key with write access

Update an editable event. Always send both coordinates together. This also adds a missing location later. An existing location cannot be removed.

| Field | Type | Description |
| --- | --- | --- |
| `latitude` | `number` | Latitude from −90 to 90. |
| `longitude` | `number` | Longitude from −180 to 180. |
| `accuracy_m` | `number?` | Optional accuracy in metres, at least 0. |
| `occurred_at` | `ISO 8601` | Time with zone offset. Responses use UTC. |

**Request** · `application/json`

```json
{
  "latitude": 53.56,
  "longitude": 10.02
}
```

**Response** · `204`

[↑ Quickstart](#start)

<a id="delete"></a>

## Delete entry

`DELETE /dogs/{dog}/events/{id}` · Guest key with write access

Permanently delete the specified event. Check id and editable in /data first.

| Field | Type | Description |
| --- | --- | --- |
| `id` | `UUID` | ID of the event to delete. |

**Response** · `204`

[↑ Quickstart](#start)

<a id="devices"></a>

## List devices

`GET /dogs/{dog}/devices` · Guest key with write access

List your guest devices for this dog. Times are Unix seconds.

| Field | Type | Description |
| --- | --- | --- |
| `status` | `string` | pending / active / revoked / expired |
| `last_used` | `integer?` | Last successful upload. |

**Response** · `200`

```json
{
  "items": [
    {
      "id": "b20fa1d83b57418d97d61b41e4eb4ceb",
      "name": "iPhone",
      "status": "active",
      "last_used": 1794904200
    }
  ],
  "enabled": true
}
```

[↑ Quickstart](#start)

<a id="issue"></a>

## Pair device

`POST /dogs/{dog}/devices` · Guest key with write access

Issue a one-time code to install the universal shortcut manually. Up to 20 active devices and pending codes per grant and dog.

| Field | Type | Description |
| --- | --- | --- |
| `name` | `string` | 1 to 48 characters after trimming spaces. |

**Request** · `application/json`

```json
{
  "name": "iPhone"
}
```

**Response** · `201`

```json
{
  "id": "b20fa1d83b57418d97d61b41e4eb4ceb",
  "code": "QL1 https://dogs.example.org p1_…",
  "expires_at": 1794904800,
  "now": 1794904200
}
```

[↑ Quickstart](#start)

<a id="revoke"></a>

## Revoke device

`DELETE /dogs/{dog}/devices/{device}` · Guest key with write access

Revoke a device or unused code. Existing entries are retained.

| Field | Type | Description |
| --- | --- | --- |
| `device` | `string` | Device ID from items[].id. |

**Response** · `204`

[↑ Quickstart](#start)

<a id="pair"></a>

## Redeem code

`POST /quick-log/pair` · p1_…

The shortcut uses the final part of the one-time code as a bearer to obtain a device key.

| Field | Type | Description |
| --- | --- | --- |
| `Body` | `text/plain` | QL1 |

**Request** · `text/plain`

```text
QL1
```

**Response** · `200`

```text
d1_…
```

[↑ Quickstart](#start)

<a id="upload"></a>

## Send queue

`POST /quick-log/events` · d1_…

Upload the device queue. Clear local entries only after QL_OK.

| Field | Type | Description |
| --- | --- | --- |
| `Body` | `text/plain` | UUID\|ISO-8601\|latitude\|longitude |

**Request** · `text/plain`

```text
c5df35c7-b643-44e1-b738-a93d24e50b15|2026-11-17T08:30:00Z|53.55|10.01
```

**Response** · `200`

```text
QL_OK
```

[↑ Quickstart](#start)

<a id="errors"></a>

## Errors

Check the HTTP status first. Retry failed uploads with the same event ID.

| HTTP | Status | Resolution |
| --- | --- | --- |
| `400` | `Bad Request` | Check fields, coordinates and timestamp. |
| `401` | `Unauthorized` | Key is missing, expired or revoked. |
| `403` | `Forbidden` | Action denied. Check the key type. |
| `404` | `Not Found` | Dog or entry unavailable. |
| `409` | `Conflict` | ID already used for different data or device limit reached. |
| `413` | `Too Large` | Maximum 4 KiB per request or 64 KiB for Quick Log. |
| `429` | `Rate Limit` | Respect Retry-After. The guest service shares a budget of 600 requests per minute. |

**Response** · `403`

```json
{
  "error": {
    "code": "denied",
    "message": "Keine Berechtigung."
  }
}
```

[↑ Quickstart](#start)

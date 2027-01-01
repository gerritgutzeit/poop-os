"""Run from the root of a clean checkout before building the two images."""

import hashlib
import json
import re
import subprocess
from pathlib import Path

import yaml


def read(path):
    return yaml.safe_load(Path(path).read_text())


repo = read("repository.yaml")
app = read("poop_os/config.yaml")
version = app["version"]
assert re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version)
assert repo["url"] == app["url"] == "https://github.com/gerritgutzeit/poop-os"
assert app["slug"] == "poop_os" and app["image"] == "ghcr.io/gerritgutzeit/poop-os"
assert app["panel_admin"] and app["ingress"] and not any(app["ports"].values())
assert set(app["arch"]) == {"amd64", "aarch64"}
assert set(app["options"]) == {"timezone", "log_level"}
assert (
    read("poop_os/relay/compose.yaml")["services"]["relay"]["image"]
    == f"ghcr.io/gerritgutzeit/poop-sync-relay:{version}"
)
for lang in ["en", "de"]:
    tr = read(f"poop_os/translations/{lang}.yaml")
    assert set(tr["configuration"]) == set(app["schema"])
    assert set(tr["network"]) == set(app["ports"])
assert (
    f'APP_VERSION = "{version}"' in Path("poop_os/backend/app/constants.py").read_text()
)
assert f"v{version}<" in Path("poop_os/frontend/src/App.vue").read_text()
assert f"## {version}" in Path("poop_os/CHANGELOG.md").read_text()
assert "GNU AFFERO GENERAL PUBLIC LICENSE" in Path("LICENSE").read_text()
tracked = set(
    subprocess.check_output(["git", "ls-files", "-z"], text=True).split("\0")
) - {""}
checks = json.loads(Path("poop_os/shortcuts/checksums.json").read_text())
for lang, suffix in [("", ""), ("-EN", "_en")]:
    f = f"poop_os/frontend/public/POOP-OS-Quick-Log{lang}.shortcut"
    assert (
        f in tracked
        and hashlib.sha256(Path(f).read_bytes()).hexdigest()
        == checks["signed" + suffix]
    )
for name in tracked:
    p = Path(name)
    assert not p.is_symlink() and not p.name.startswith(".env"), name
    assert not set(p.parts) & {
        "data",
        "node_modules",
        "dist",
        ".ssh",
        "__pycache__",
        "api_token",
        "allow.json",
        "options.json",
    }, name
    assert not re.search(r"\.(db.*|sqlite.*|pem|key|p12|tar|gz|zip|log)$", name), name
    data = p.read_bytes()
    assert not re.search(rb"-----BEGIN (?:OPENSSH |RSA |EC )?PRIVATE KEY-----", data), (
        name
    )
    assert not re.search(rb"(?i)(?:ghp_|github_pat_)[a-zA-Z0-9_]{32,}", data), name
    assert not re.search(
        rb"(?i)(?:relay_(?:admin_)?token|api_token)[\"']?\s*[:=]\s*[\"']?[a-zA-Z0-9_-]{35,}",
        data,
    ), name
    assert not re.search(
        rb"(?:/home/[A-Za-z0-9._-]+/|100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d+\.\d+)", data
    ), name
print("version=" + version)

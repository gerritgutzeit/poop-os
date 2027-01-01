"""An optional private, host-pinned SSH transport for the Mac signing helper."""

import json
import re
import subprocess


def configured(settings):
    folder = settings.data_dir / "shortcut-signer"
    return all(
        (folder / name).is_file() for name in ("config.json", "identity", "known_hosts")
    )


def sign(settings, code, language):
    folder = settings.data_dir / "shortcut-signer"
    cfg = json.loads((folder / "config.json").read_text())
    if not isinstance(cfg, dict):
        raise ValueError("Invalid signer config")
    host, user = cfg.get("host"), cfg.get("user")
    if not (
        isinstance(host, str)
        and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9.-]*", host)
        and isinstance(user, str)
        and re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_-]*", user)
    ):
        raise ValueError("Invalid signer target")
    try:
        result = subprocess.run(
            [
                "ssh",
                "-F",
                "/dev/null",
                "-T",
                "-i",
                str(folder / "identity"),
                "-oBatchMode=yes",
                "-oIdentitiesOnly=yes",
                "-oIdentityAgent=none",
                "-oConnectTimeout=6",
                "-oStrictHostKeyChecking=yes",
                "-oHostKeyAlias=poop-os-signer",
                "-oGlobalKnownHostsFile=/dev/null",
                "-oUserKnownHostsFile=" + str(folder / "known_hosts"),
                "-l",
                user,
                host,
                "poop-os-sign-v1",
            ],
            input=json.dumps({"code": code, "language": language}).encode(),
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=45,
        )
    except subprocess.TimeoutExpired as exc:
        raise TimeoutError from exc
    if (
        result.returncode
        or not result.stdout.startswith(b"AEA1")
        or not 1024 < len(result.stdout) < 524288
    ):
        raise ValueError("Missing signed shortcut")
    return result.stdout

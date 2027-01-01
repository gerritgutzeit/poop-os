"""macOS forced command. Only build the local Quick Log template for one fixed origin."""

import json
import os
from pathlib import Path
import plistlib
import re
import subprocess
import sys
import tempfile

from build_quick_log import CODE, build


def personalized(request, origin):
    if not isinstance(request, dict) or set(request) != {"language", "code"}:
        raise ValueError
    code = request["code"]
    match = re.fullmatch(CODE, code) if isinstance(code, str) else None
    if not match or match[1] != origin or request["language"] not in ("de", "en"):
        raise ValueError
    workflow = build(request["language"])
    (question,) = workflow.pop("WFWorkflowImportQuestions")
    params = workflow["WFWorkflowActions"][question["ActionIndex"]][
        "WFWorkflowActionParameters"
    ]
    assert params[question["ParameterKey"]] == ""
    params[question["ParameterKey"]] = code
    return plistlib.dumps(workflow, fmt=plistlib.FMT_BINARY)


def main():
    if os.environ.get("SSH_ORIGINAL_COMMAND") != "poop-os-sign-v1":
        return 1
    os.umask(0o077)
    try:
        origin = Path(__file__).with_name("origin.txt").read_text().strip()
        data = sys.stdin.buffer.read(1025)
        if len(data) > 1024:
            return 1
        workflow = personalized(json.loads(data), origin)
        with tempfile.TemporaryDirectory() as work:
            source = Path(work) / "input.shortcut"
            output = Path(work) / "Quick-Log.shortcut"
            source.write_bytes(workflow)
            subprocess.run(
                [
                    "/usr/bin/shortcuts",
                    "sign",
                    "--mode",
                    "anyone",
                    "--input",
                    str(source),
                    "--output",
                    str(output),
                ],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=32,
                check=True,
            )
            sys.stdout.buffer.write(output.read_bytes())
        return 0
    except (OSError, ValueError, subprocess.SubprocessError):
        return 1


if __name__ == "__main__":
    sys.exit(main())

"""Collect the upstream notices from the exact npm ci installation."""

import json
import re
from pathlib import Path

frontend = Path("poop_os/frontend")
packages = json.loads((frontend / "package-lock.json").read_text())["packages"]
blocks = [
    "POOP/OS · Web dependencies and typefaces\nGenerated from package-lock.json by scripts/notices.py"
]
for folder, meta in sorted(packages.items()):
    if not folder or meta.get("dev"):
        continue
    base = frontend / folder
    name = folder.split("node_modules/")[-1]
    texts = [
        f.read_text().strip()
        for f in sorted(base.iterdir())
        if f.is_file()
        and re.fullmatch(r"(licen[cs]e|notice|copying)([.-].*)?", f.name, re.I)
    ]
    if not texts and name == "murmurhash-js":
        texts.append(
            (base / "README.md").read_text().split("## License (MIT)")[1].strip()
        )
    assert texts, name
    blocks.append(
        f"{name} {meta['version']} · {meta['license']}\n\n" + "\n\n".join(texts)
    )
(frontend / "public/third-party.txt").write_text(
    "\n\n----------\n\n".join(blocks) + "\n"
)

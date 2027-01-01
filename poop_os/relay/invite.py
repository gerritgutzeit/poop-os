"""Legacy static allow.json only. For 0.6.0 deployments use manage.py invite."""

import hashlib
import json
import re
import secrets
import sys
from pathlib import Path

key = sys.argv[1]
if not re.fullmatch("[0-9a-f]{64}", key):
    raise SystemExit("Expected a household public key")
p = Path("allow.json")
data = json.loads(p.read_text()) if p.exists() else {}
if key in data:
    raise SystemExit("Already invited")
token = secrets.token_urlsafe(32)
data[key] = hashlib.sha256(token.encode()).hexdigest()
p.write_text(json.dumps(data, indent=2))
print(token)

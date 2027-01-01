"""Local administration for the Docker relay. Only this CLI grants or disables delegated administration."""

import argparse
import json
import os
import sys
from datetime import datetime, timezone

from server import Mailbox


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for name in ("invite", "rotate", "revoke", "admin"):
        sub.add_parser(name).add_argument("key")
    sub.add_parser("list")
    sub.add_parser("admin-off")
    sub.add_parser("import-allowlist")
    args = parser.parse_args()
    if os.getenv("ALLOWLIST"):
        parser.error("Legacy ALLOWLIST mode active. Migrate to database mode first.")
    box = Mailbox(os.getenv("RELAY_DB", "/data/relay.db"))
    try:
        if args.action == "import-allowlist":
            box.import_allowlist(json.load(sys.stdin))
        elif args.action == "admin":
            print(box.delegate(args.key))
        elif args.action == "admin-off":
            box.delegate()
        elif args.action == "list":
            for item in box.members():
                stamp = item["last_used"]
                print(
                    item["key"],
                    datetime.fromtimestamp(stamp, timezone.utc).isoformat()
                    if stamp
                    else "-",
                )
        elif args.action == "revoke":
            box.revoke(args.key)
        else:
            print(box.issue(args.key, rotate=args.action == "rotate"))
    except (ValueError, TypeError, AttributeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

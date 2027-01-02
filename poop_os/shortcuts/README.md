# Quick Log for iPhone

[Deutsch](README.de.md) · [Guest HTTPS setup](../DOCS.md#iphone-and-guest-access)

1. Select the dog. As the operator or a guest with editing rights, open **System → Quick Log**. Give this installation a name and choose **Create code**.
2. Download the signed shortcut in the selected language. If necessary use Safari on the guest HTTPS domain with `/quick-log-en.shortcut` or `/quick-log.shortcut` for German. Check the expected HTTPS domain and paste the full code at import.
3. Run once online within ten minutes to pair. Check the requested permissions. This first run connects the device without recording an entry. If pairing fails after the code was consumed, revoke the installation and use a new code.
4. Give it the dog's name and place it on the Home Screen or Action Button. Subsequent runs capture time and location. Use one installation per dog and keep both copies when importing another.

## Offline use and privacy

The shortcut writes an event with a stable ID to its queue before sending. A later run adds a new event and retries outstanding events. Avoid simultaneous runs. Offline capture requires working location services and access to the Shortcuts folder.

The device write key and pending coordinates are plain text files with a `POOP-OS-` prefix in Shortcuts. iCloud may sync them between devices. Protect the folder and imported shortcuts. Revoke a lost device in **System → Quick Log**. That prevents further uploads but cannot erase remote files. Up to 20 active devices or open codes are allowed per dog and grant. Device credentials only allow new entries.

## Personalised files

An [optional Mac signing helper](SIGNING.md) creates a private, preconfigured shortcut for a friend's dog. Import the file and run it once before its pairing deadline. Only generic templates belong in the repository.

## API overview

Open `/api-docs` on your guest origin to browse the API, search by title, method or path, and copy examples in cURL, Python or Node.js. The separate friend read key only permits GET profiles, data, stats and events for the managed dog, even when the guest can also view your first dog.

Use `GET /api/v2/dogs/{dog}/events?limit=5&offset=0` to fetch the latest five visible entries. The limit defaults to 10 and accepts 1–100. Pass `next_offset` as the next offset until it is null. New entries can shift the order. Totals-only grants use `/stats` or `/data`.

Send credentials in the `Authorization: Bearer <token>` header over HTTPS. Keep tokens out of URLs. The guest token follows the assigned permissions. A separate writer token only creates entries for the shared dog. Use [this synthetic event](example-event.json) as a starting point and generate a distinct ID for each new entry.

| Method and path | Use |
| --- | --- |
| GET /api/v2/profiles | Read accessible dogs and rights |
| POST /api/v2/dogs | Create a dog within the quota with a JSON `name` |
| PATCH /api/v2/dogs/{dog} | Rename your own dog |
| GET /api/v2/dogs/{dog}/data | Read allowed totals and events |
| GET /api/v2/dogs/{dog}/stats?days=30 | Read totals and a count per day for 1 to 90 days, without the journal |
| POST /api/v2/dogs/{dog}/events | Create an event. 201 created, 200 repeated, 409 conflicting ID. Omit both coordinates if the place is unknown |
| PATCH /api/v2/dogs/{dog}/events/{id} | Change or add both coordinates together or change the timestamp, optionally accuracy |
| DELETE /api/v2/dogs/{dog}/events/{id} | Remove an entry you control |
| GET or POST /api/v2/dogs/{dog}/devices | List devices or issue a pairing code with a JSON `name` |
| DELETE /api/v2/dogs/{dog}/devices/{id} | Revoke a device or code |
| POST /api/v2/quick-log/pair | Redeem the token part of the one-time setup code |
| POST /api/v2/quick-log/events | Send queued events using a device token |

Invalid credentials return 401, denied operations 403 or 404. Retry after a rate limit (429) without changing the event IDs.

## Templates

The two signed files are distributed in `frontend/public`. The [generator](build_quick_log.py) is the source for both languages. [Checksums](checksums.json) cover both unsigned templates and signed files. Rebuilding an edited shortcut requires signing it on macOS and repeating the device tests. Never embed a personal token, profile or deployment URL.

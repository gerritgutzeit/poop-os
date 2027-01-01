# Poop Sync

[Deutsch](README.de.md) · [App setup](../DOCS.md)

A relay holds encrypted snapshots for invited households. Each sender controls the shared fields. Both sides run their own app and exchange public keys under **Sync → Households**. Verify the full 64-character keys through a second channel before trusting them. Each household needs a distinct identity. Never copy a private key or app database to a friend.

## A · Host inside Home Assistant

Set **relay_host_url** to a dedicated HTTPS origin such as `https://sync.example.org`. Leave **relay_url** and **relay_token** empty. Set the manager account. Point a trusted reverse proxy at port 8787 of the app. Keep the guest service on a different origin and port 8766. Restart and select **Sync → Server access → Enable hosting**. Add the peer and invite it. The host uses its own local mailbox. Pausing retains tokens and pending packets until expiry. To close the listener, clear the host address and restart.

## B · Run the standalone Linux server

From this directory use Docker Compose. With an accessible container registry run `docker compose pull` and `docker compose up -d --no-build`. To build from source run `docker compose build` followed by `docker compose up -d --no-build --pull never`.

You can also download the matching `poop-sync-relay-0.9.0-linux-amd64.tar.gz` or `poop-sync-relay-0.9.0-linux-arm64.tar.gz` from the [beta release](https://github.com/gerritgutzeit/poop-os/releases/tag/v0.9.0). Compare its SHA-256 digest with `SHA256SUMS`, load it with `docker load -i FILE.tar.gz` and run `docker compose up -d --no-build --pull never`.

The default endpoint is `127.0.0.1:8787` on the host. A proxy in a separate container can join the relay via the existing Nginx Proxy Manager network. Put `NPM_NETWORK=your_proxy_network` in .env and run `docker compose -f compose.yaml -f compose.npm.yaml up -d`. Target `poop-sync-relay:8080` inside that network. Use both files when recreating the service. For a proxy on a different machine bind a specific private interface, restrict access to the proxy and protect traffic across untrusted links.

Use the actual verified public keys in place of the placeholders. Invite the operator first. Commands that issue tokens print a secret once. Deliver each token privately and avoid recording terminal output.

```bash
docker compose exec -T relay python manage.py invite OPERATOR_KEY
docker compose exec -T relay python manage.py list
docker compose exec -T relay python manage.py admin OPERATOR_KEY
```

The operator saves the invitation token as **relay_token** and the separate administration credential as **relay_admin_token**. Both are required for administration. The `admin` command assigns one operator and replaces any previous administration credential. `admin-off` removes this permission without stopping ordinary sync. Only the local CLI may assign the operator.

Under **Sync → Invitations & access**, add a verified household, invite it, copy the invitation privately and hide it. The message includes the relay address, the participant's personal access token and your public key. Clipboard sync may copy it to other devices. Check last access here, rotate a lost token or revoke a household. If a response was interrupted, refresh before retrying. To administer participants with the CLI instead, use `invite KEY`, `rotate KEY` or `revoke KEY`. Revoking the operator through the CLI also clears delegated administration.

## HTTPS proxy

Require TLS and forward GET and PUT on `/v1/boxes` and its subpaths. For delegated administration also route POST on `/v1/admin/households`. Forward Authorization, X-Poop-Admin and the X-Poop-Household response header. Do not cache packets or log keys, request paths or bodies. Set a per-client rate limit at the proxy. The relay has a shared ceiling of 2400 API requests per minute. Allow payloads of up to 2,000,000 bytes. Without a token `GET https://sync.example.org/v1/boxes` should return **401**. A 404 usually means wrong routing. A 502 indicates the proxy cannot reach the relay.

## Join and share

1. Set **relay_url** and **relay_token** from your own invitation. Leave **relay_host_url** and **relay_admin_token** blank as a participant. Restart.
2. Add the other household under **Sync** with a verified public key. Refresh. Joining alone shares no dog data.
3. Share totals once for a test dog and refresh the receiving app. Choose the last timestamp, coarse or exact map and continuous delivery only if wanted. Each direction requires a separate share. Optional MQTT sensors are selected by the recipient.
4. For a normal withdrawal revoke the data share first, then sync the sender and recipient and confirm removal. Immediate account revocation clears pending packets in both directions, including deletion messages. Previously received copies, exports and backups may remain.

## Retention and operations

PyNaCl Box encrypts snapshots between verified households. The relay sees public keys, timing and sizes. The proxy also sees IP addresses. A relay can delay or withhold packets. There is no forward secrecy for stored ciphertext if a private key is later disclosed.

Allow up to 32 invited households, 64 channels per direction per household pair and one current packet per channel. Packets expire after 31 days and are cleaned up on startup, listing or writing. Running senders check for changes roughly once a minute and renew continuous snapshots at least daily.

Before upgrading, stop the service and back up the entire `messages` volume and Compose configuration. Keep the project and volume names. The SQLite database is in `/data/relay.db`. For an old file-based allowlist, remove the old ALLOWLIST setting and mount, start the new service and run `docker compose exec -T relay python manage.py import-allowlist < allow.json` once. Verify the list. Never delete a live volume when updating. A rollback may require the matching backup.

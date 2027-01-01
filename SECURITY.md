# Privacy and security

## Report privately

Use [GitHub private vulnerability reporting](https://github.com/gerritgutzeit/poop-os/security/advisories/new) when available. During the private preview contact the repository owner directly through your invitation channel. Describe the affected version, expected behaviour and a minimal example using invented data. Never post tokens, hostnames, raw locations, screenshots of real journals or backups in public issues. The preview has no guaranteed response time.

## Who can read what

- The app stores the journal and sync identity in its own data directory. A manager selected by Home Assistant user ID controls the panel. Home Assistant administrators, the host operator and anyone with a backup may have broader technical access. Protect MQTT, dashboards and history separately.
- A guest may see totals, their contributions or all shared entries. Writing and guest-owned dog quotas are explicit options. The host can access a hosted dog's database. Never expose the Ingress, Supervisor or local shortcut ports as a public service.
- Loading a basemap contacts OpenFreeMap after an explicit browser choice. The provider can see IP address and map area. The radar and statistics do not need map tiles. Reload to reset the choice.
- Quick Log files can include a live device token and precise unsent locations. The Shortcuts folder may sync over iCloud. Revoke lost devices and remove old files on the device.
- A relay handles encrypted snapshots. Public keys, packet lengths, access times and network metadata remain observable. Verify keys independently. There is no forward secrecy for stored ciphertext. Recipients can retain copies. Revoke a data share and let both households sync before removing a relay account.
- Only the designated operator gets the relay administration token. Never distribute it in an invitation. Store secrets separately from source. Use dedicated HTTPS origins, disable caching and keep headers, bodies and URLs containing keys out of logs. Add per-client limits at the reverse proxy. Application limits are shared ceilings per listener and reset on process restart.

## Incident response

Revoke the affected guest, device or relay access. Rotate compromised credentials, disable delegated administration at the relay if needed, review backup access and warn affected households privately. A leaked household private key needs a new trusted identity and a new verification exchange. A token change alone cannot repair a disclosed encryption key.

## Deutsch

Sicherheitsprobleme bitte vertraulich über GitHub oder während der Testphase direkt über den Einladungskanal melden. Keine echten Standorte, Schlüssel, Sicherungen oder unbereinigten Protokolle anhängen. Bei Verlust den betroffenen Zugang sperren und Schlüssel erneuern. [Datenschutz und Zugriffsrechte](poop_os/DOCS.de.md) · [Grenzen der Verschlüsselung](poop_os/relay/README.de.md#daten-und-grenzen)

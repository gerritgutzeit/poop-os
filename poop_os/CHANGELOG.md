## 0.14.0

- Open the matching journal entries from each dashboard total. Switch dogs with the new profile picker and manage guest permissions, renewals and revocations separately on small screens.
- Search the journal by date, time, source or ID. Sort, inspect, edit and delete individual entries. Managers can export selected rows on the current page as JSON.
- Filter entries without a place and add coordinates later. When all entries lack coordinates, the map offers a shortcut to the journal.
- Includes the changes from 0.11.2 through 0.13.1, including the statistics endpoint, optional locations and dependency updates. Back up before updating. Upgrades from versions before 0.13.0 rebuild the journal table on first start. Restore the backup to roll back.

## 0.13.1

- Update the web dependencies within their current major versions, including Vue and MapLibre, and build with Node 24.
- Collect future dependency updates in one monthly pull request. Behaviour, data and the API are unchanged.

## 0.13.0

- Log an entry without a location when the place is unknown, in the interface and through POST /api/v2/dogs/{dog}/events. Add the coordinates later with an edit.
- Entries without a location count in totals, charts and sensors and appear in the journal as unknown place. The map, radar and shared maps leave them out. Exports contain empty coordinates.
- Quick Log and the older local shortcut API still require a location.
- Back up before updating. The journal table is rebuilt and keeps all entries. Versions before 0.13.0 cannot handle entries without a location, so restore the backup if you go back.

## 0.12.0

- Read totals and a count for each of the last 1 to 90 days with GET /api/v2/dogs/{dog}/stats. Dashboards no longer need to download the whole journal.
- The endpoint follows the existing access rules and accepts the separate read key. Data and stored formats are unchanged.

## 0.11.2

- Remove three unused interface components. Behaviour, data and the API are unchanged.

## 0.11.1

- Keep the map and location picker visible after consent in Home Assistant and the guest interface. Maps still load only after consent.

## 0.11.0

- Manage local profiles and hosted guest dogs in Dogs. Review counts, rename a dog, export its journal, or pause and restore access.
- Protect the primary profile and require deactivation and name confirmation before deleting another dog. Block deletion while a sync revocation or a linked guest profile still needs the dog.
- Existing profiles start active. The new status table leaves current events, credentials, device pairings and MQTT identities unchanged. Back up before updating.

## 0.10.1

- Invite a friend with a separate dog profile, guest access and an independent read-only API key. Sharing your first dog is optional and read-only.
- Share personalised, single-use iPhone shortcuts through an optional signing Mac. Manual pairing remains available.
- Copy dog-specific API examples from System and page through recent entries with GET /api/v2/dogs/{dog}/events.
- Back up before updating. The new friend access table leaves existing profiles, permissions, devices and MQTT identities unchanged.

## 0.9.0

- First public beta for Home Assistant OS. Add the repository from the installation badge or the app store. Keep the existing app and your backups until you have verified any migration.
- Add a quick guide for invited households and validate the images for amd64 and arm64. Standalone relay hosting remains optional.
- Publish downloadable Docker archives with checksums. Existing invitations, profiles and MQTT identities keep their format.

## 0.8.0

- Prepare the Home Assistant repository and multi-platform images for the app and standalone relay. Add English documentation and retain German guides.
- Use `poop_os` as the new repository slug. New journals use `poop_os.db`. Keep older database files and MQTT identities when the original data directory is available. Refuse ambiguous directories with two databases.
- Restrict journal access in the panel to the manager. Ask before contacting the map provider. Limit API traffic on the external listeners.
- Update the test toolchain, lock Python dependencies with hashes and include third-party notices and a source link.

## Earlier private builds

0.7 added delegated administration for the external relay. 0.6 added built-in hosting. 0.5 introduced setup, translation and neutral MQTT identities. Earlier versions implemented guest profiles, Quick Log and the journal.

[Full German history](CHANGELOG.de.md)

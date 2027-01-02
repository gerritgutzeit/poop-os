# POOP/OS 0.14.0

[Deutsche Anleitung](DOCS.de.md) · [Project](https://github.com/gerritgutzeit/poop-os)

## First launch

1. Start the app and open the panel as a Home Assistant administrator. The wizard shows your Home Assistant user ID. Copy it into **Configuration → manager_user_id**. Check **timezone**. The default is `Europe/Berlin`.
2. Save, restart the app and reopen the panel. Only the selected user can complete setup and access the journal through Ingress. Keep the manager ID up to date if you replace your account. Administrators with host or configuration access can still access local data.
3. Choose English or German and enter the first dog's name. Select **Open overview** to start locally. The other choices lead to Quick Log or Sync. All public services are optional. Language can be changed per browser.

## Reading the journal

The four totals and the radar describe the selected dog. Filters narrow charts, map results and journal entries. Today and the rolling 7- and 30-day windows follow the configured time zone. Missing records tell you nothing about what happened on that day. Intervals use consecutive matches. The busiest window spans three whole hours and can cross midnight.

The radar uses the median position and a radius covering at least 90 percent of entries with coordinates. Open the map for all positions. When you allow maps, your browser requests tiles from OpenFreeMap, which can observe your IP address and the area being viewed. Markers are drawn in your browser. Reload to clear the choice. Location entry using the device requires browser permission.

Select **Today**, **7 days**, **30 days** or **Total** to open that period in the journal. Use the time heading to reverse the sort order and select a row to inspect it. Search by date, time, source or ID. Managers can export up to ten selected entries on the current page as JSON. This file may include exact locations. Changing pages clears the selection.

Choose **Show in journal** to see entries without a place. Select the location filter again to clear it. Use **Edit** to add both coordinates or correct just the time. Deleting an entry requires confirmation.

If you log an entry afterwards and do not know the place, choose **Save without a place**. It counts in totals, charts and sensors and appears in the journal as **Unknown place**, but not on the map, in the radar or among places. Open the entry and choose **Edit** to add coordinates later. Map shares in Sync leave it out. Quick Log always records a place.

When MQTT is available, the suggested first sensor IDs are `sensor.poop_os_main_last_poop`, `sensor.poop_os_main_count_today` and `sensor.poop_os_main_count_total`. More profiles get their own devices. Renaming a dog keeps its IDs. For received profiles, sensors are opt-in. Their totals reflect the sender's time zone. Review dashboard, MQTT and history access independently.

## Manage dogs

As the Home Assistant manager, open **Dogs** or **System → Manage dogs**. The list includes household profiles and dogs hosted for guests. Filter by status, open a profile, rename it or download its journal as JSON. Files may contain exact locations. Dogs received from other households are managed in **Sync**.

**Deactivate** hides a dog from the selector and pauses guest access to that dog, Quick Log and outgoing updates. Its journal stays on this installation. MQTT sensors become unavailable. Other dogs on a guest pass remain independent. You can still revoke the entire pass in **System**. Inactive guest dogs still count towards their owner's limit.

**Reactivate** restores the same profile and MQTT IDs. Unexpired credentials and paired devices can work again. Queued entries and ongoing shares may resume. Copies already shared are not withdrawn by pausing.

**Delete** appears only after deactivation. Back up or export first. Revoke outgoing shares in **Sync** and send the revocations before deleting. If other dogs depend on a pass issued for this dog, deletion is blocked to protect their access. Type the current name to confirm. This removes the local journal, linked credentials, device pairings and MQTT discovery for that profile. Backups and copies elsewhere are unaffected. The primary profile can be renamed but cannot be deactivated or deleted.

## iPhone and guest access

For local use leave **public_url** empty. For Quick Log outside your home or a guest without Home Assistant, set it to a dedicated HTTPS origin such as `https://dogs.example.org`. Route the reverse proxy to app port **8766** over a trusted private network. Map the host port only if the proxy needs it. Restart the app. Use a valid certificate, enforce HTTPS, turn off caching, limit requests per client and keep credentials and request bodies out of logs. Do not forward the Home Assistant interface, Ingress or the legacy write port.

Open the guest domain from a phone. Without a token, `GET /api/v2/profiles` should return 401 and `GET /api/v1/setup` should return 404. Set up [Quick Log](shortcuts/README.md) using a pairing code. Each installation gets a separate key.

**System → Share** lets you grant totals, the guest's own entries or the full journal with exact times and locations. Keep editing off for a read-only share. Optionally allow guests to create their own dogs under **System**. They can edit and delete all entries for those dogs, including ones entered by the operator. The operator co-manages those profiles and has access to the database. Lowering a quota does not remove existing profiles.

Share the guest token privately. Changes to a grant can invalidate device access. Renewal replaces old credentials, retaining existing profiles. Expiry or revocation blocks access. Copies, exports and downloaded locations may survive. The guest service and the local shortcut API each accept at most 600 API requests per minute per listener. The guest service limits write bodies to 4096 bytes except for Quick Log batches up to 64 KiB.

## Host a friend's dog

Choose **System → Invite a friend**. Enter a guest name, dog name and duration. You both manage this new dog and all its entries. Other dogs remain private. Optionally allow viewing the first dog's exact locations and times. Remove this extra permission at any time under **Manage**.

Send the guest invitation privately and the separate API read key separately. The read key only covers the new dog. Replacing it leaves the guest session and devices intact. Renewing a guest replaces both keys for 90 days and requires pairing again. Revocation disables all its keys and devices and retains the journal.

With an [optional signing Mac](shortcuts/SIGNING.md), send a personalised shortcut file. The recipient imports it and runs it once online before the displayed deadline. The next run logs an entry. Otherwise the guest can use **System → Quick Log** to pair manually.

Open `/api-docs` at the guest origin for a searchable German and English API reference. Personal links include a dog ID in the fragment, never a secret. The examples use synthetic data. Dashboards can poll `GET /api/v2/dogs/{dog}/stats` for totals and daily counts without downloading the journal. See [the guest API](shortcuts/README.md#api-overview).

## Another Home Assistant household

Use [Poop Sync](relay/README.md). Each household retains its own database. Exchange public keys and verify them through a second channel. Each dog and recipient needs a separate share. Choose totals, last timestamp, a coarse or exact map and a single snapshot or continuing updates. Coarse locations round each coordinate to two decimal places. Patterns can still reveal routines. Received profiles are read-only.

## Backups and upgrades

Keep a private app backup before each upgrade. It contains precise locations, keys and credentials. JSON and CSV exports are not full backups. A new repository installation does not inherit the local app's data or entity registry. The compatibility path applies only when an existing data directory is actually available. A legacy journal retains its original name and MQTT identities. If both database names exist, stop and resolve the conflict from verified backups. Never run two copies with the same sync identity or MQTT IDs.

Upgrading from a version before 0.13.0 rebuilds the journal table to allow entries without a place. Versions before 0.13.0 still start with the updated database, but requests and map shares fail once it contains such an entry. Make a backup before updating and restore it if you go back.

For existing local shortcuts, `POST /api/v1/poops` on the private port 8765 remains scoped to the first profile. Keep the port closed unless required. For rollback, retain the previous image, export new entries and restore the matching app backup on the original instance.

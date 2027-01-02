![POOP/OS · A dog journal for Home Assistant](docs/images/poop-os.svg)

[Deutsch](README.de.md) · [Setup](poop_os/DOCS.md) · [Quick Log](poop_os/shortcuts/README.md) · [Guest API](docs/api/README.md) · [Poop Sync](poop_os/relay/README.md) · [Privacy](SECURITY.md) · [Changelog](poop_os/CHANGELOG.md)

# POOP/OS

When was your dog's last poop? Check the dashboard before heading out, log a location from your iPhone and see how your dog's routine changes throughout the week. Each dog has its own journal on your Home Assistant.

**0.14.0 · Beta** · Home Assistant OS · English and German

Back up any existing installation before testing. Repository installs have a separate data directory. Read the [migration notes](poop_os/DOCS.md#backups-and-upgrades) before switching.

[![Add the POOP/OS repository to Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fgerritgutzeit%2Fpoop-os)

## Install on Home Assistant OS

1. Open the button above or go to **Settings → Apps → Install app → ⋮ → Repositories**. Add `https://github.com/gerritgutzeit/poop-os`.
2. Select **POOP/OS**, install it and start the app. Open its panel as a Home Assistant administrator.
3. Copy your user ID into **Configuration → manager_user_id**, check the time zone, save and restart. Choose English or German and enter the name of your first dog.

Supported architectures are **amd64** and **aarch64**. You can start with all external ports disabled. MQTT, iPhone pairing, guest access and sync are optional.

## Friends without Home Assistant

[Host a friend's dog](poop_os/DOCS.md#host-a-friends-dog) and share the guest page privately. Use the [API quickstart](docs/api/README.md#start) to read the [five latest entries](docs/api/README.md#events) or [journal statistics](docs/api/README.md#stats). Open `/api-docs` on the guest site for interactive examples.

## Joining a friend's relay

1. Open **Sync → Households** and give your friend your public key. Compare both public keys over a second channel.
2. Enter the invitation's `relay_url` and `relay_token` in the app configuration, save and restart. Leave `relay_admin_token` and `relay_host_url` empty.
3. Add the other household with its verified public key. Refresh **Sync**. Try a one-time share of totals for a test dog first. An invitation alone shares no journal entries.

[More about invitations](poop_os/relay/README.md#join-and-share) · [Beta test checklist](poop_os/RELEASE.md#public-beta-checklist)

![Milo's sample journal on desktop](docs/images/desktop.png)

## A walk in three screens

<p><img width="31%" src="docs/images/setup.png" alt="First run and language choice"> <img width="31%" src="docs/images/mobile.png" alt="Milo’s last entry and weekly counts on a phone"> <img width="31%" src="docs/images/stats.png" alt="Hourly activity chart filtered by source and day"></p>

All screenshots use synthetic entries. No live location history is included.

| What you want to do | Where to start |
| --- | --- |
| Check the last entry or compare days, times and places | [Journal and statistics](poop_os/DOCS.md#reading-the-journal) |
| Log a walk in one tap, including offline retries | [Quick Log for iPhone](poop_os/shortcuts/README.md) |
| Give someone without Home Assistant their own dog or read-only access | [Guest page and API](poop_os/DOCS.md#iphone-and-guest-access) |
| Connect two independent households | [Poop Sync invitations](poop_os/relay/README.md#join-and-share) |
| Host a private relay on Linux | [Docker Compose](poop_os/relay/README.md#b--run-the-standalone-linux-server) |

## Questions

**Does a friend get my entire journal?** No. A server invitation grants access to the relay. You choose the dog, recipient, frequency and fields in a separate share. A household that hosts your guest profile can access the local database.

**Where are locations stored?** The app uses local SQLite. The optional basemap contacts OpenFreeMap after you opt in. Quick Log stores pending entries in the Shortcuts folder, which iCloud may sync. See [privacy and data boundaries](SECURITY.md).

**Can I run it without Home Assistant?** The complete app targets Home Assistant OS. The standalone Docker image provides the sync relay. Guests can use a browser and an API on a host's instance.

**Why is my app missing?** Verify Home Assistant OS, the repository URL, architecture and access to the package. Check Supervisor logs for image pull errors. Remove credentials and locations before reporting an issue.

[Development and release checks](poop_os/RELEASE.md) · [Report a bug](https://github.com/gerritgutzeit/poop-os/issues) · [Security reports](SECURITY.md)

© g.utze.it · [GNU AGPL-3.0-only](LICENSE) · [Third-party notices](THIRD_PARTY.md)

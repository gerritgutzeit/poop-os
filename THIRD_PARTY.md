# Dependencies and data sources

The project code is licensed under [AGPL-3.0-only](LICENSE). Third-party software, fonts, map data, container base layers and platform components retain their respective licenses.

- [Web library and font license texts](poop_os/frontend/public/third-party.txt) are generated from the [npm lockfile](poop_os/frontend/package-lock.json). Vue uses MIT, MapLibre GL JS uses BSD-3-Clause and the locally bundled Inter Tight, IBM Plex Mono and Barlow Condensed fonts use the SIL Open Font License.
- The [app](poop_os/backend/requirements.txt) and [relay](poop_os/relay/requirements.txt) use pinned Python packages. Core components include FastAPI (MIT), Uvicorn and Starlette (BSD-3-Clause), Pydantic and HTTPX (MIT or BSD), PyNaCl (Apache-2.0) and Eclipse Paho MQTT (EPL-2.0 or EDL-1.0). Distribution metadata and upstream license files remain in the images.
- Basemaps are provided by [OpenFreeMap](https://openfreemap.org/) using [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). MapLibre displays the style's attribution on the map. No map tiles are bundled.
- The signed Shortcuts templates accompany [their generator](poop_os/shortcuts/build_quick_log.py). Apple, iPhone and Shortcuts are marks of Apple Inc. Home Assistant is a separate project. This community app is independently maintained.

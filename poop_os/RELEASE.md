# Development and release

0.13.1 targets Home Assistant OS. The stable repository URL is `https://github.com/gerritgutzeit/poop-os`. Keep this URL and the `poop_os` slug stable.

## Local checks

Use Node 24 and Python 3.12. From the repository root in an isolated Python environment run

```bash
python -m pip install PyYAML
python -m pip install --require-hashes -r poop_os/backend/requirements.txt
python -m pip install -r poop_os/backend/requirements-dev.txt
(cd poop_os/frontend && npm ci && npm test && npx vue-tsc --noEmit && npm run build)
python scripts/notices.py
python scripts/check_release.py
(cd poop_os/backend && python -m pytest -q)
```

Run the development server from `poop_os/backend` with `POOP_OS_DATA_DIR` pointing to an empty directory and `POOP_OS_STATIC_DIR` set to the absolute frontend/dist path. Run `python -m app` and visit http://127.0.0.1:8099/. Development mode grants local manager access. Use invented entries. Never proxy this development listener.

Update each requirements.in deliberately. Compile each with `uv pip compile --universal --python-version 3.12 --generate-hashes --no-annotate --no-header requirements.in -o requirements.txt`. Regenerate third-party notices when npm packages change. Use a fresh clone for releases. The workflow runs verification for pull requests and builds on relevant main pushes. It publishes commit-specific GHCR images and tags both with the manifest version only after architecture checks. Bump versions before changing shipped files. Do not republish a stable version. Both package visibilities need separate verification.

Dependabot opens one pull request a month with minor and patch updates for npm, Docker images and GitHub Actions. Major versions and the Python requirements stay manual. Its pull request does not bump the app version or regenerate the notices. Add both to its branch before merging. Without the bump, a merge overwrites the published images of the current version. Pull request checks do not build the images, so build them locally when a base image changes. Security updates are controlled in the repository settings and can open extra pull requests.

## Public beta checklist

- Verify clean installation on amd64 and aarch64. Check the manager wizard, denied access for another user, locale switching and MQTT discovery. Start with synthetic data. Report the OS version, architecture and steps to reproduce in a GitHub issue. Remove credentials, log headers, names, private hostnames and locations before posting.
- Test two independent Home Assistant instances and a real iPhone. Validate offline replay, one-time and continuous shares, the chosen precision, revocation after disconnection, guest limits, device replacement and optional MQTT cleanup. Test both signed shortcut languages.
- Back up any existing local app including its data. A repository app uses its own Supervisor identifier. Do not uninstall the original or run a second copy of the same identity. Test restoring a copy and compare event counts, device credentials and entity registry identifiers before any migration.
- Confirm branding and redistribution rights, inspect the signed templates and release archive, check logs for locations and tokens, and validate the private reporting channel.
- Before a stable tag, check anonymous manifest pulls and add the repository from a fresh Home Assistant OS instance. Confirm the button works, update the status in the README, verify the release notes and match the Git tag to the app version. Keep experimental status until the pilot passes.

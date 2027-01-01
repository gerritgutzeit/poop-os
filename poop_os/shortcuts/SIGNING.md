# Optional Mac signing for friend invitations

Use this option if the recipient should only have to import a file and run it once. It requires an operator-controlled Mac with Remote Login, Python 3 and the Shortcuts app. Sign in to Shortcuts first. The ordinary ten-minute code workflow does not require this setup.

The host initiates a connection to the Mac on its private network. Do not expose a signing web service. The Mac accepts only a language and a one-time code for its configured HTTPS origin. It always builds the reviewed local Quick Log template. It does not accept a workflow, a URL override or shell instructions from the requester.

[Apple receives the shortcut for validation](https://support.apple.com/guide/shortcuts-mac/apd455c82f02/mac). For personalised files this includes the public guest origin and a single-use pairing code. Only sign when you intend to send the file privately. Anyone who receives it before first use can pair an installation for that dog. Pairing expires after at most 24 hours or at the grant expiry, whichever is earlier. The file contains no guest or API read key. Use **System → Quick Log** to revoke a lost file or phone. Revoking the guest also invalidates all its devices.

## Provision a dedicated identity

Back up the app before changing its data directory. Run these commands inside the app container with administrative access. Keep the private key in the app data directory. Use a new identity for each installation. The app does not need your personal SSH key.

```sh
set -eu
umask 077
mkdir /data/shortcut-signer
cd /data/shortcut-signer
ssh-keygen -q -t ed25519 -N '' -C poop-os-signer -f identity
cat identity.pub
```

On the Mac, copy `build_quick_log.py` and `sign_friend.py` from this release into `~/.poop-os-signer/` under the signing account. Set permissions so only that account can change this directory. Create `~/.poop-os-signer/origin.txt` containing the exact guest origin, for example `https://dogs.example.org` without a trailing slash. Check the Mac's host key locally.

```sh
cat /etc/ssh/ssh_host_ed25519_key.pub
ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub
```

Append **one line** to the signing account's `~/.ssh/authorized_keys`. Replace the sample key with the app's public key and use the actual absolute script path. Keep the restrictions in place.

```text
restrict,command="/usr/bin/python3 /Users/USERNAME/.poop-os-signer/sign_friend.py" ssh-ed25519 APP_PUBLIC_KEY poop-os-signer
```

Inside the app, put the verified public host key and the private-network destination in `/data/shortcut-signer` as follows. The alias `poop-os-signer` must stay unchanged. Replace the example values. The host can be an IPv4 address or a DNS name.

```sh
cd /data/shortcut-signer
umask 077
printf '%s\n' 'poop-os-signer ssh-ed25519 MAC_HOST_PUBLIC_KEY' > known_hosts
printf '%s\n' '{"host":"mac.local","user":"USERNAME"}' > config.json
```

Reload the app panel. **System → Invite a friend** now offers **Sign shortcut**. Choose the recipient's language. If signing fails, the pairing is cancelled and access to the profile remains intact. Check reachability, the host key, origin, access to the Shortcuts app and its sign-in. Never publish personalised files or this directory. App backups contain the SSH identity. To disable signing, remove this one key line on the Mac and move the signer directory out of the app data directory. Update the Mac scripts together if the template changes.

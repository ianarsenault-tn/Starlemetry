# Starlemetry MFD hosting

Players only need Starlemetry and a browser. For setup, see [Pair a phone or tablet](../docs/USER-GUIDE.md#pair-a-phone-or-tablet).

## Maintainer workflow

The main website stays on GitHub Pages. A Cloudflare Worker on `mfd.starlemetry.com` serves a dedicated MFD client and introduces two WebRTC peers. Build the static files from the same sources as the desktop MFD. The map downloads its viewer on first use. A separate public thumbnail directory loads when the list becomes visible. Every device requests the same directory so these requests reveal no particular map selection. Do not publish the desktop dashboard, launcher, models, telemetry samples or user data to the Worker.

Before a release, keep a separate copy of the preceding **pairing/public** directory. **PATH_TO_PREVIOUS_MOBILE** points to this Windows build output. If needed, reproduce it from the previous tag in a separate checkout using its locked studio dependencies. Confirm the public script and both content-addressed resources match the previous build. Record their SHA-256 values in **pairing/previous.py** and keep the matching Windows ZIP for the upgrade check.

Run from the repository root with Python, Node.js and Wrangler 4 installed on the maintainer PC. For local development only, a fresh checkout can omit **--previous-mobile**. A release build must include the preceding resources.

```powershell
npm ci --prefix studio --ignore-scripts
python -B pairing/build.py --previous-mobile PATH_TO_PREVIOUS_MOBILE
node checks/worker.mjs
node checks/mobile_recovery.mjs
wrangler deploy --config pairing/wrangler.jsonc --dry-run
wrangler dev --local --var EMULATOR:1 --ip 127.0.0.1 --port 52789 --inspector-port 52890 --config pairing/wrangler.jsonc
```

With the launcher and simulator built, run `python -B checks/direct_mfd.py` in a second terminal. The test uses temporary device settings. Set `STARLEMETRY_EXE` to a different launcher filename when testing a development build. Set `SL_MFD_TEST_ADDRESS` to the PC's own private IPv4 address to exercise the selected adapter.

The [Windows verifier](../docs/BUILD.md#verify-a-windows-release) can run the local emulator and both browser suites for a packaged build. Stop any manual emulator before running the verifier.

The release build verifies the old script and carries forward only the exact immutable atlas and thumbnail files it requests. A player may have opened a phone tab before the update and never visited the map. Its first visit still requests the original URLs. Shared files use one copy. Ordinary rebuilds keep the verified prior map once staged. A changed file fails validation.

Run the [cross-version pairing check](../docs/BUILD.md) with **--previous-mobile**. It opens the map for the first time using old and new phone clients with each PC release. Check that a remembered display still opens locked without a new code.

Only successful public files named with their SHA-256 digest receive immutable caching. The unversioned `/atlas.js` remains available to existing 0.13 tabs. The desktop and phone builds reject changes to the 0.13 model ID order until a new protocol is negotiated. Verify each current and retained map resource in a fresh browser after deployment. Compare its decoded bytes to the SHA-256 in the URL.

After review, deploy with `wrangler deploy --config pairing/wrangler.jsonc`. Keep the emulator flag local. Set `SL_MFD_LIVE=1` for the same test against the published service with normal certificate validation. Also check a physical iPhone on Wi-Fi. Scan the invitation in the Camera app, open Safari, allow local network access if prompted, enter the eight digits, and confirm that the MFD reconnects after a reload. Try a view-only pairing before enabling controls.

## Connection boundaries

- The 0.13 desktop advertises `navigation` during pairing or resume. Older hosts never receive the new operations. The map requests an indexed model or a route projection over the paired link. Location names are matched against the public catalog on the PC. The Worker receives no target, selected model or waypoint.
- The PC-only `/api/touch/controls` route changes the saved permission. Turning access off invalidates the device's commands, including pending unlocks. Neither remote transport exposes this route.

- Keep the PC dashboard tab open. New and restored web pairings use a private IPv4 adapter, no STUN or TURN service, and no additional HTTP listener on the LAN.
- The QR fragment contains a random invitation secret. The phone removes it before displaying the PIN form. The browsers address a room by a digest and exchange one AES-GCM protected WebRTC offer and answer. The Worker accepts only a loopback dashboard origin and the MFD origin for their respective roles. Connection metadata such as IPs, timestamps and the room digest can be visible to Cloudflare. The Worker keeps no message history.
- The browsers close their signaling sockets when the encrypted data channel opens. The desktop tab dispatches only MFD requests to a dedicated loopback endpoint. The PC still decides pairing, expiry, view-only access and game permissions. Never expose the dashboard token over the data channel.
- A temporary resume failure preserves the browser pairing. Only an explicit 410 from a current host with a mismatched saved credential retires the matching browser record. Forgetting in the browser does not revoke access on the PC. Game commands are never replayed. Only a busy map read gets one automatic retry.
- Remembering rotates the invitation secret and issues a separate browser credential. PC state is protected under the Windows user account. Protect the hosting account and review client updates as trusted application code. A browser trusts the JavaScript served by this origin.
- Leave the legacy offline listener available for existing bookmarks. Changing the hosting protocol for future versions requires compatibility with installed desktops or a new protocol path.

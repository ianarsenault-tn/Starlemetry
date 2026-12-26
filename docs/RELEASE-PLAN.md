# Starlemetry 1.0 release plan

## Definition of done

A new Windows player can install, connect locally, pair a second display, fly, land, record, replay, reconnect and upgrade without losing work. The release must include the portable ZIP, installer, checksums, matching mobile client and complete public documentation. Confirm that downloads, pairing and guides work after the approved publication. Keep development builds and simulator profiles isolated from the user's installation. A milestone is a development target until explicitly released.

The comparison baseline is **0.13.1** at `3fd8fb8a7002c6e1574632e0fad4729b6aae4098`. Compare each candidate with that release and its immediate predecessor under equivalent conditions. Keep the official telemetry SDK, existing model detail, animation and responsiveness. Every command requires deliberate input. Lock on reconnect and never retry a command automatically. Keep telemetry private and avoid logging session secrets. Separate observations, estimates and reference data.

## Milestones

| Target | Player outcome | Evidence required |
| --- | --- | --- |
| 0.14 · In development | Adaptive Flight on a phone or tablet, manual lock, precision landing, quantum destination models, warning preferences, optional screen wake and keyboard help | [Cockpit verification](#cockpit-verification) |
| 0.15 | Multiple MFD pages, touch editing, presets by vehicle and layout exchange | Migrate saved layouts, edit by touch and keyboard, round-trip an export and safely reject invalid imports without activating a command |
| 0.16 | Save favorites, plan advisory multi-stop routes and sync personal waypoints. Expand the [POI directory and mining overlay](MAP-EXPANSION.md) | Verify parent bodies, coordinate sources and resource filters, waypoint conflicts, offline access and parity across displays |
| 0.17 | Prioritize alerts, review flight analytics, record and replay | Check alert timing, legacy recordings, interrupt recovery, time seeking and silent read-only playback |
| 0.18 | Windows installer and portable ZIP, guided setup, update notices, patch notes and backup | Test clean install, upgrade, rollback, export and restore with disposable profiles containing existing settings, pairings and recordings |
| 0.19 | Resolve release blockers, improve accessibility and performance | Repeat the pairing and gameplay matrix, review privacy and compatibility, measure CPU, memory and telemetry cadence and document open issues |
| 1.0 | Release candidate, approved publication and live verification | Freeze candidate and hashes, check packages and public copy, secure release approval, publish matching mobile client, packages, screenshots, notes, README, wiki, website and guide, then verify live links and pairing |

## Cockpit verification

Host and paired browser use the same flight director. Navigation data is requested only for Map and foreground Flight. The PC filters the location fields. The paired display stores preferences in its own browser. Only the active surface uses the shared map renderer.

- Initial Windows simulator and local HTTPS browser checks passed with view-only access, explicit command authorization, revocation, landing warnings, manual lock, touchdown, Wala for Wiley Flats, Port Tressler, unknown destinations and return to cruise. Verified viewport bounds in 320 × 640, 390 × 844, 667 × 375, 844 × 390, 768 × 1024 and 1024 × 768 Chromium contexts.
- The flight logic tests cover stale data, duplicate samples, gear and sink priority, fuel, estimate stability, rearming and wake requests including refusal and release. These are simulated platform responses.
- The Windows 0.14 development ZIP passed the isolated suite in `checks/verify_windows.py`. SHA-256 is `77205fa629b1b0254600e9262c10413c4eacca1d08228dda26180365fa156b26`. The full suite ran the extracted Windows launcher, SDK-based local simulator, local HTTPS pairing and an emulated Worker with a direct WebRTC connection. It covered explicit control grants and revocation, locked reconnects, view switching, command safeguards, shortcut help, layout editing, debrief logic and narrow layouts.
- Asset checks verified all 452 package models and the corresponding animation tracks of the 32 paired globes. The 205 station transfers were lossless. The shared renderer opens on first use and keeps the prior quality settings. The emulated Worker served the compressed atlas script at 180,306 bytes and the optional thumbnail catalog at 664,865 bytes. Map navigation requests had a 512 ms median and a 1,073 ms maximum in one software-rendered run. The earlier full-suite baseline had a 624 ms median and a 1,144 ms maximum. The mixed navigation sequence changed, so use the side-by-side cadence check below for comparable measurements.
- Physical iPhone and tablet behavior, battery management, Safari reconnects and actual in-game flight remain separate from browser simulation. Hands-on validation is deferred. No publication or change to the installed build is part of this development pass.

### Paired request intervals

Run `python -B checks/paired_cadence.py <baseline-zip> <candidate-zip>` with each ZIP in its versioned directory and the matching checksum beside it. The previous release and the baseline are both 0.13.1 for this comparison. The tool checks the archives, uses temporary profiles and samples foreground requests on the same Windows host in headless Chrome at 390 × 844 over loopback HTTPS. Each figure below is a median in milliseconds from one five-second window per phase, after settling, with 26–27 intervals per window.

| Simulated flight | 0.13.1 | 0.14 |
| --- | ---: | ---: |
| Parked MFD | 182.7 | 183.1 |
| Flight cruise | 182.6 | 182.7 |
| Flight approach | 182.4 | 182.7 |
| Flight to Wiley Flats | 182.7 | 182.2 |

The maximum measured interval in the candidate was 183.8 ms. The 0.14 jump included the Wala model. The prior release displayed standard Flight instruments throughout. These observations check steady-state polling only. Startup, model transfer time, display latency, in-game FPS, network jitter, CPU, GPU and physical phone battery cost need separate checks.

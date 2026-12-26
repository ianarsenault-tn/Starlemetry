# Starlemetry 1.0 release plan

## Definition of done

A new Windows player can install, connect locally, pair a second display, fly, land, record, replay, reconnect and upgrade without losing work. The release must include the portable ZIP, installer, checksums, matching mobile client and complete public documentation. Confirm that downloads, pairing and guides work after the approved publication. Keep development builds and simulator profiles isolated from the user's installation. A milestone is a development target until explicitly released.

The comparison baseline is **0.13.1** at `3fd8fb8a7002c6e1574632e0fad4729b6aae4098`. Compare each candidate with that release and its immediate predecessor under equivalent conditions. Keep the official telemetry SDK, existing model detail, animation and responsiveness. Every command requires deliberate input. Lock on reconnect and never retry a command automatically. Keep telemetry private and avoid logging session secrets. Separate observations, estimates and reference data.

## Every public release

Refresh [Starlemetry.com](https://starlemetry.com/) with each stable release, including maintenance releases. Follow the [website release procedure](RELEASE-SITE.md) before and after publication. The site is a separate gh-pages branch. A successful Windows upload alone does not finish a release.

## Milestones

| Target | Player outcome | Evidence required |
| --- | --- | --- |
| 0.14 · Locally verified | Adaptive Flight on a phone or tablet, manual lock, precision landing, quantum destination models, warning preferences, optional screen wake and keyboard help | [Cockpit verification](#cockpit-verification) |
| 0.15 · Locally verified | Windows setup and updates brought forward, multiple MFD pages, touch editing, presets by vehicle and layout exchange | [MFD workspace verification](#mfd-workspace-verification) and [installation and website checks](#installation-and-website-checks) |
| 0.16 · Locally verified | Save favorites, plan advisory multi-stop routes and sync personal waypoints. Expand the [POI directory and mining overlay](MAP-EXPANSION.md) | [Navigation verification](#navigation-verification) and [mining and station revision](#mining-and-station-revision) |
| 0.17 · Locally verified | Prioritize alerts, review flight analytics, record and replay | [Alerts and replay verification](#alerts-and-replay-verification) |
| 0.18 · Locally verified | Guided setup, settings backup, restore and packaging refinements | [First launch and recovery verification](#first-launch-and-recovery-verification). Windows shell integration still needs an interactive test. |
| 0.19 · Local checks passed | Faster return to a paired display, keyboard focus and compatibility checks | [Paired display and upgrade verification](#paired-display-and-upgrade-verification). Windows integration and physical devices remain separate. |
| 1.0 · Published | Installer, portable build, mobile client and guides | [Publication and verification](#publication-and-verification) |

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

## MFD workspace verification

On the packaged 0.15 build, the Windows simulator and headless browsers passed layout migration, shared and vehicle presets, the six-page limit, renaming and reordering, touch and mouse control moves, keyboard editing, validated JSON exchange and canceling an unsaved draft. Switching vehicles kept the draft with the original vehicle. Stale writes, conflicting saves, invalid imports and old-client overwrites were rejected without sending a simulator command.

- The paired device and dashboard picked up revisions in both directions with controls locked. Ending PC sharing displayed the offline message and disabled the editor. The next connection resumed locked. Both local HTTPS and an emulated pairing service with a real WebRTC channel passed.
- Checked 320 × 640, 390 × 844, 667 × 375, 844 × 390, 768 × 1024 and 1024 × 768 viewports. Button targets measured at least 44 × 44 CSS pixels. The smallest portrait view scrolls vertically. No horizontal scroll was needed.
- The packaged suite passed flight transitions, warnings, single command delivery, replay calculations, the desktop and mobile controls, 452 models and 32 globe animation checks. A subsequent workspace test also checked canceling shared changes and captured the page organizer for the website. These are simulated results.

## Installation and website checks

**0.15 development snapshot.** Installer and dashboard changes are in commit c3f5892. The following packages include the later MFD workspace changes and disconnect fix. SHA-256 identifies the actual artifacts tested. Rebuild and recheck the final tagged candidate.

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| Windows ZIP | 666,657,059 | 3d3ce29af4b0dbb17cbddec1ac9d63ac3d4927b09d5da1cc99c3d9a9978de833 |
| Setup | 666,781,184 | 76ded6a2d4b71ea2d1abfb787b72fed67f07d80d3484b9617dff1ae898d859dc |
| Patch | 63,337,472 | f3254bb59a77376a34079a2408ba93331107f50b81058e969a5b8fe09df864e2 |

- The Windows suite passed on the extracted launcher, including both pairing transports, mobile cockpit, controls, recovery, model integrity, desktop settings and the update dialog. Simulated update states covered Later, cancellation, the full download option, restart refusal and offline use. The feed test covered stable version ordering, metadata, redirect restrictions, digest mismatch and Windows download marking. An anonymous read of the real GitHub endpoint returned v0.13.1, which has no installer or automatic upgrade path.
- The isolated setup test matched all 469 files to the ZIP, including 452 models. Broken and missing model sources left the active installation unchanged. Rollback and the next upgrade retained unrelated files. The patch saved 90.5% of download bytes. It still needs local space for a complete installation and the previous build.
- Starting from the verified 0.13.1 ZIP, a paired test browser reconnected without a new code with controls locked. Tested both local HTTPS and the emulated Starlemetry.com introduction service using direct WebRTC. The local profile test also checked a recording by hash, an MFD layout, instrument and action pins, display choices, a second restart, new flight preferences and disabled automatic checks. This preserves the existing single remembered pairing per Windows account.
- The first website check at 9be27c6f57d017074ef990b88790ee51417bc119 checked all six routes but missed a stale inline ZIP hash in the 0.13.1 guide. The ZIP, GitHub asset digest and checksum file agreed. A separate guide correction links to the checksum file. The local check intentionally rejected that site against development 0.15. The read-only release workflow is staged locally. Check it on GitHub after publication.
- Before release, verify a real signed or unsigned installer handoff from a published test package on a disposable Windows profile, Windows publisher prompts, Start menu registration, restart, Installed apps removal and rollback. The automated installer runs in verification mode and skips OS integration. Physical iPhone and game tests remain deferred. The running installation and live services were left alone.

### Website preview

The Pages preview in the separate site checkout at **d925c69** follows the standalone 0.13.1 checksum correction **0658439**. Neither commit is a deployment. The new release check accepted the corrected 0.13.1 checkout against the public package and rejected the old guide. All six 0.15 routes passed a local package comparison. Headless Chromium checked 1440, 390 and 320 pixel widths with an offline API, gallery filtering, guide search and fragment links. Simulated GitHub responses verified complete stable updates and rejected a missing checksum, wrong download URL and prerelease. A disposable second release retained prior notes, dates and package links. The publication check rejected an undated preview.

### Paired display cadence

Median request intervals in milliseconds across the same four foreground loopback simulator sequences. Each sample contained 26 or 27 intervals. These measurements cover polling cadence only.

| State | 0.13.1 | 0.14 | 0.15 |
| --- | ---: | ---: | ---: |
| Parked MFD | 182.6 | 182.6 | 182.5 |
| Cruise | 182.8 | 182.5 | 182.6 |
| Approach | 182.5 | 182.6 | 182.5 |
| Quantum | 182.5 | 182.1 | 182.1 |

The observed maxima across all four samples were 185.7, 185.7 and 183.7 ms respectively. The simulator does not perform a background release lookup. Measure startup and downloads in the Windows release rehearsal as well.

## Navigation verification

The first 0.16 development package added advisory plans, synchronized personal waypoints and saved destinations. The [mining and station revision](#mining-and-station-revision) below supersedes this package. Neither is a public release.

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| Windows ZIP | 666,671,748 | 9400009c00fbe9adbe1888fed2d72e4cfe3c1428af4095fd72879042ca40d720 |
| Setup | 666,796,032 | fc4c14fdb871c58f3d0018abd26f9b38b80a7ca5340e49240ee6d7c6df14d255 |
| Patch | 63,355,904 | 3621ae821eb915e328565ada6793f5ff2b279b7ef5fcd39769f8fcae2ba13bd0 |

- The isolated packaged Windows suite passed, including local HTTPS and emulated pairing with a direct WebRTC channel. Saved Wiley Flats on Wala, added Area18 and Port Tressler, starred, reordered and advanced stops manually. View only allowed plan changes with no game commands. Checked six phone and tablet sizes with 44 pixel minimum targets in the planner.
- This first package had 981 selectable IDs. The bridge builds its allowlist from the same resolver as the displays. Entries are tied to the pinned model order and normalized local names. Preserve these IDs or migrate the stored data when retiring or renaming locations. The test used a full 64-place list, 64 stars and 12 stops. Invalid IDs, duplicates, unauthorized reads and writes, too many destinations, oversized input and unknown fields were rejected. A lost save stayed unconfirmed until refresh. A stale save could not replace newer data. The plan survived a dashboard reload and a launcher restart. A damaged file was retained for recovery.
- The offline development viewer also passed navigation through all three systems, orbit selection, site details and small layouts. It keeps the original tab-only waypoint when a PC bridge is absent.
- Both the published 0.13.1 ZIP and the pinned 0.15 development ZIP passed the local upgrade rehearsal to this build. Unpacked setup and patch files matched all 469 files from the new ZIP. The remembered HTTPS display resumed locked without entering a code. Previous layouts, action pins and a flight recording survived. The two-page vehicle preset from 0.15 matched the complete saved workspace before and after another restart. Windows setup ran only in its isolated verification mode. A separate test confirmed the remembered WebRTC pairing from 0.13.1 resumed locked without a code on this package using a local Worker emulator.
- Pages preview **1e9b477** carries forward the unpublished 0.15 changes without adding a fictitious public release. The hosted guide preview includes the packaged plan instructions. Browser checks passed at 320, 390 and 1440 pixels. The 0.13.1 maintenance correction is independently staged. The preview and workflow require publication before the checks run on GitHub.

### Navigation polling comparison

Foreground loopback HTTPS polling medians in milliseconds, with 26 or 27 intervals per phase. All builds used the same simulator, Windows host and browser size as the prior comparison. Every archive passed the model integrity check.

| State | 0.13.1 | 0.15 | 0.16 |
| --- | ---: | ---: | ---: |
| Parked MFD | 182.6 | 182.6 | 182.6 |
| Cruise | 183.0 | 182.5 | 182.6 |
| Approach | 182.5 | 182.5 | 182.6 |
| Quantum | 182.5 | 181.9 | 182.1 |
| Wala on map | 182.2 | 182.4 | 182.5 |
| Planner open | — | — | 182.5 |

Maximum observed intervals were 186.1, 183.6 and 184.4 ms respectively. The samples measure browser polling times only. Physical devices, real Wi-Fi, game performance, command latency and operating-system installer integration remain separate tests.

## Mining and station revision

0.16 development packages with the optional mining layer and expanded Levski directory.

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| Windows ZIP | 666,683,465 | fda8d99b2dfef158e6712a1e6f26ad8c1fcd4c51b21390b510aa24ed9c4a8e4b |
| Setup | 666,807,808 | 5d9401e14f7ce9916eff5238bf20137a1eab9cd44bd947cfe7afb5e7d4dc4e89 |
| Patch | 63,367,168 | 8e88f4fd62d6d2f64dc332d03ddb404d396075fed08b4c7908a0aaabe44d40d2 |

- Compared the two generated destination lists. All 981 existing IDs remain selectable. The 10 additions are inside Levski. **checks/map_inventory.py** found 531 sites, 489 positioned, 42 area only and 60 facilities. The resolver found all 25 mining worlds and five system-level belt reports. The [selection and its limits](MAP-EXPANSION.md) are documented separately.
- The packaged Windows suite passed with simulated game data. Verified the ZIP, all 452 models, all 237 map assets and 32 original globe animation tracks. Exercised the paired map through local HTTPS and a local Worker with a WebRTC channel. Tested the mining sheet at six touch sizes. Filtering preserved the existing plan and did not send game commands. Tested no results, mismatched equipment, wrong versions, stale or ambiguous names, scoped station notes and links to a system rather than a false surface coordinate. The offline viewer released all result rows after 16 open, filter and close cycles.
- Foreground loopback medians in milliseconds for 26 or 27 intervals per phase, using the same simulator and browser configuration. Maximum observed intervals by package were 186.9, 183.6 and 183.7 ms. This measures polling cadence. It does not establish actual game frame rate, device performance or network latency.

| State | 0.13.1 | 0.15 | 0.16 |
| --- | ---: | ---: | ---: |
| Parked MFD | 183.3 | 182.6 | 182.6 |
| Cruise | 182.5 | 182.6 | 182.5 |
| Approach | 182.5 | 182.6 | 182.5 |
| Quantum | 182.5 | 182.5 | 182.0 |
| Wala on map | 182.5 | 182.4 | 182.0 |
| Wala with mining layer | — | — | 182.2 |
| Mining sheet open | — | — | 182.4 |
| Planner open | — | — | 182.2 |

Both upgrade rehearsals from 0.13.1 and 0.15 passed with this ZIP and the matching patch and setup in isolated verification mode. Checked 469 unpacked files, corrupt and missing model sources, rollback and preservation of user files. Both simulated HTTPS devices resumed locked with existing pairings. Profiles, recording and preferences survived. The 0.15 multi-page preset survived another restart. The local Worker test also resumed an existing 0.13.1 WebRTC pairing with controls locked.

Local Pages preview **e3c77e647bfd2b7ead9c55f7fb6932f5997b9861** includes two simulator images, mining instructions, station totals, features and notes. All six routes passed at widths 320, 390 and 1440 with the release API offline. Tested newer, incomplete, unexpected URL and prerelease responses separately. The staging test corrected stale station totals in a temporary copy and preserved archived release text. Phone captures now use the portrait style throughout the guide.

Publication, real game and physical display verification remain outstanding. No Windows user installation, public release or hosted client was changed.

## Alerts and replay verification

0.17 development build. Tested with isolated profiles, the SDK simulator and browser automation.

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| Windows ZIP | 666,687,830 | 09f00971285c1e5d236db0358b882f64bac45008ab9f76655054eb058c2180af |
| Setup | 666,811,904 | 5731df5e683782cab563cc656ede6de387d1b07dc11db0bcff3d4fe00186ba16 |
| Patch | 63,371,264 | 373e320ed06f5863425fe5bfde6296327568fc33e08e4461a424eeaf4b7082b4 |

- The Windows package suite verified all 452 models and exercised both pairing methods, cockpit transitions and control permissions. Tested concurrent incoming missile and equipment warnings, suppression of minor advisories and persistence of warning preferences. Replay events describe changes in the leading alert. They cannot establish the number of hits.
- Recorded from the simulator and replayed by timestamp, bookmark and debrief highlight. Checked the keyboard shortcut and narrow header layouts, interrupt recovery, older recordings, invalid bookmarks and the 64 bookmark limit. The one-hour fixture contained 72,000 samples in 78.4 MiB. The index built in 0.5 seconds and supported seeking in both directions. A bookmark is written with the next sample or on clean stop. A sudden process loss may lose the most recent unflushed data.
- Compared median time between paired browser requests in milliseconds over five seconds per state in **checks/paired_cadence.py**. Used the same computer, a foreground browser, simulated flight and loopback HTTPS. These numbers measure polling only. They do not measure frame rate, Wi-Fi latency or game input delay.

| State | 0.13.1 | 0.16 | 0.17 |
| --- | ---: | ---: | ---: |
| Parked MFD | 183.0 | 183.0 | 182.8 |
| Cruise | 182.5 | 182.6 | 183.0 |
| Approach | 182.5 | 182.6 | 182.5 |
| Quantum | 182.5 | 182.5 | 182.5 |
| Wala on map | 182.6 | 182.6 | 182.5 |
| Wala with mining layer | — | 182.5 | 182.4 |
| Mining sheet open | — | 182.5 | 182.5 |
| Planner open | — | 182.6 | 182.5 |

The largest observed interval in the 0.17 run was 184.1 ms. Each window contributed 26 or 27 intervals.

Both Windows upgrade rehearsals, from 0.13.1 and 0.16, passed in isolated verification mode. The ZIP, setup and patch matched across all 469 files. Verified rejection of missing and damaged model sources, rollback and preservation of unrelated files. The simulated HTTPS phone rejoined locked without a code in both cases. The recording digest, pins, layouts and display choices survived. After a second restart the new warning and startup preferences persisted. The 0.16 run also retained a two-page vehicle preset, favorites, saved destinations and stop order. The alternative WebRTC path through the local Worker emulator also resumed a remembered 0.13.1 display locked without pairing again.

The local **Starlemetry.com** preview at **858a7fa0f2c04237668c1831a19505ce9defef4a** includes the packaged replay and alert instructions, simulator screenshot, current patch notes, links and file sizes. All six pages passed at 320, 390 and 1440 pixels with an offline release API. Tested complete and incomplete newer releases, unexpected asset URLs and prerelease responses. The site history test rejects outdated shortcut text and checks that published notes survive future releases.

OS integration, physical phone and in-game checks, publication and live validation remain outstanding. The installed app and public services were left unchanged.

## First launch and recovery verification

0.18 is an isolated development build. The player flows are documented in the [installation guide](INSTALL.md#first-launch) and [settings guide](USER-GUIDE.md#back-up-and-restore-settings).

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| Windows ZIP | 666,760,479 | ce78dc412f3713645921e5d36250c5e521e5afa7fc5cb384b03bad2eb8d9002a |
| Setup | 666,884,608 | fbe91bdfe0e970ba59fcbb2364d84e253e3edfb2242d296bf457652fd1c4ea8a |
| Patch | 63,444,480 | 7a4be4bbc0fa158d35584242f261a4c5e7c066616e54f60d4902429b7346e6ab |

- **Packaged app.** The isolated Windows suite checked all 452 models, 237 paired map assets, 32 globe animation tracks and both connection methods. Simulated flight transitions, reconnect, permissions, touch layouts, update prompts and offline help passed. The 72,000-sample replay fixture indexed in 1.0 s in this run. The updater tests also covered version ordering, redirect handling, download integrity, patch fallback and the Windows file zone.
- **First use.** Verified the atlas shortcut at six viewport sizes and the setup and restore dialogs at 1440 × 960, 390 × 844, 320 × 640 and 740 × 375. Tested skipping and reopening setup, navigating to pairing, connecting to the simulator and opening backup from a new profile.
- **Settings.** Verified download, validation, preview, cancel, restore, reload, one-step undo and recovery on restart. Rejected invalid sections and stale previews. Tested edits with identical counts. Held a settings file open to force rollback and checked the original file bytes. An interrupted restore was simulated by leaving the previous portable profile at the pending path. Verified recovery before normal startup. Checked that the portrait, flight and update preference stayed local and that applying changes was blocked during telemetry and recording.
- **Upgrades.** Ran setup in verification mode and applied the patch from both 0.13.1 and 0.17. All 469 files agreed with the ZIP. Rejected missing or damaged assets and verified rollback and preservation of untracked files. The existing simulated HTTPS phone retained its pairing and certificate. Its authorized API rejected access to backup and restore. Verified the original recording by digest, including a 0.17 bookmark. The two-page preset, route, saved places and favorites persisted. A local Worker and two browser instances also resumed the 0.13.1 WebRTC pairing. After restoring PC settings, both pairing methods reconnected locked with no new code.
- **Website.** Local Pages preview **90cb461ae2357bbff09d79bb0bdf4dd1440e49b9** includes the new atlas, setup and restore screenshots, packaged instructions, release notes, links and download sizes. Tested all six pages at widths 320, 390 and 1440. Tested stale text, future patch history and incomplete, unexpected URL, prerelease and newer stable responses. Public services remain unchanged.

### 0.18 performance comparison

**checks/paired_cadence.py --resources** ran sequentially on the three ZIPs with the same simulator, Chrome dashboard and paired browser on loopback HTTPS. Each five-second window produced 26 or 27 intervals. Median time between requests is in milliseconds. CPU measures the Windows bridge process as a percentage of one logical processor. The first window includes startup work. These short runs exclude browser, GPU and game resource costs.

| State | 0.13.1 ms | 0.17 ms | 0.18 ms | 0.13.1 CPU | 0.17 CPU | 0.18 CPU |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Parked MFD | 182.3 | 182.8 | 184.0 | 24.0% | 23.4% | 30.0% |
| Cruise | 182.6 | 182.7 | 183.7 | 4.1% | 7.8% | 7.8% |
| Approach | 182.2 | 182.8 | 183.5 | 4.4% | 3.7% | 3.1% |
| Quantum | 182.3 | 182.3 | 182.9 | 0.9% | 2.5% | 3.4% |
| Wala on map | 182.1 | 182.3 | 182.8 | 1.2% | 1.9% | 0.9% |
| Wala with mining layer | — | 182.3 | 182.4 | — | 2.8% | 2.5% |
| Mining sheet open | — | 182.2 | 182.4 | — | 1.6% | 1.9% |
| Planner open | — | 182.3 | 182.5 | — | 2.2% | 0.9% |

| ZIP | Highest sampled working set | Highest sampled private commit | Longest polling interval |
| --- | ---: | ---: | ---: |
| 0.13.1 | 177.4 MiB | 126.7 MiB | 183.4 ms |
| 0.17 | 178.3 MiB | 127.4 MiB | 184.3 ms |
| 0.18 | 179.0 MiB | 128.0 MiB | 185.9 ms |

All three builds reported 19.5–19.8 Hz at the end of each window with zero gaps and zero interruptions. The largest difference in median polling time between 0.18 and 0.13.1 was 1.7 ms during startup.

A second run used **--parked-only --resources** in reverse order. It sampled the parked MFD again after a further 12 seconds. There were no SDK gaps or interruptions. The higher 0.18 CPU reading needs longer, repeated profiling in 0.19 before attributing it to the app or accepting sustained performance.

| ZIP | CPU after pairing | CPU on second sample | Second median interval | Second working set |
| --- | ---: | ---: | ---: | ---: |
| 0.18 | 22.8% | 3.4% | 182.9 ms | 177.4 MiB |
| 0.17 | 18.4% | 1.6% | 182.7 ms | 171.1 MiB |
| 0.13.1 | 20.9% | 0.3% | 182.3 ms | 169.7 MiB |

The installer verification path leaves the registry and Start menu untouched. Actual Windows integration, browser and GPU profiling under sustained load, physical devices and in-game behavior remain open. No app restart, live deployment or public release was performed.

## Paired display and upgrade verification

**0.19** is a local development package. The installed copy, Windows settings and public services stayed unchanged.

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| Windows ZIP | 666,761,302 | dc3d22e86ccd56f1fbfd3c9442c94e12a627bce40082c3ad305135b822f84451 |
| Setup | 666,885,632 | bae4b68d1a77a1ec6214c6d75d2b123c97bc6ce1b1c404edab46105531bcfe1f |
| Patch | 63,445,504 | efb6d7c1f942fb514941c8dc138939683c855cdaf34d556fd9f33ddee14b371c |

- **Returning to a paired display.** Both phone transports cancel the five-second background wait on foregrounding. If a read is in flight, the display discards that reading and asks again after completion. The delayed-response fixture verified one outstanding read and a single polling loop. The trigger test verified one send on a busy response. Chrome and Playwright WebKit both requested a fresh local sample within the 1.2-second test window, with controls locked and no action sent. This used a synthetic visibility event and a responsive simulator. A suspended browser, a connection timeout or rejoining the PC can still take longer.
- **Controls and privacy.** The desktop opens Edit layout at the layout selector. Saving or cancelling moves focus to the MFD dialog. With reduced motion enabled, the simulated vehicle, combat and flight panels passed horizontal overflow and basic control label checks at 320 × 640, 390 × 844, 844 × 390 and 768 × 1024. The offline phone requested only local resources. The paired interface denied access to settings, export, restore, updater, recordings and diagnostics. The direct pairing test used a local Worker emulator and checked invitation rotation, permissions, link loss, reconnect and legacy compatibility.
- **Packaged application.** The Windows suite passed all 452 model checks, 237 mobile map assets, 32 globe animation tracks, 205 station transfers, flight transitions, layout edits, warning settings, backup recovery, updater prompts and recording tests. The 72,000-sample replay indexed in 0.5 seconds in this run. The separate updater suite covered version selection, asset URLs, patch fallback and file integrity.
- **Upgrades.** From 0.13.1 and 0.18, verify-only setup and patch, rollback, reactivation and cleanup preserved unrelated files. All 469 installed files matched the ZIP. Both upgrades retained a remembered local HTTPS display, recording, instruments, pins and preferences across relaunch. The 0.18 fixture also preserved a bookmark, multi-page preset, favorites and route order. The separate local WebRTC upgrade from 0.13.1 rejoined locked without a code after a settings restore. The actual Windows shortcut helper created and removed temporary links with the correct target, working folder and rollback argument, leaving unrelated shortcuts intact.
- **Website.** Local Pages preview **a3d2bea980a69ff701fa3896cbf2467cd94738d9** includes the new recovery guidance and cumulative notes. All six routes passed at 1440, 390 and 320 pixels. The site check validated 117 section links. A renamed guide heading, stale instructions, broken download targets and incomplete releases were covered by negative tests. All 45 guide images decoded at the declared resolution. The browser check now waits for the visible chapter's lazy image before decoding it.

### Sustained performance comparison

Measured each verified Windows ZIP on the same PC with Chrome, simulated SDK data and a foreground HTTPS display. The 0.13.1 and 0.18 runs preceded the 0.19 run. The setup dialogs were closed on both displays. After an initial five seconds and another twelve seconds of warm-up, each run sampled three parked windows, cruise, approach, quantum and the Wala map for 15 seconds each. The final three mining and trip views ran for five seconds each on the builds that support them.

| ZIP | Initial CPU | Parked CPU, three windows | Parked working set, MiB | Parked median intervals, ms | PC / phone main thread, third window |
| --- | ---: | --- | --- | --- | --- |
| 0.13.1 | 24.4% | 2.2%, 1.6%, 0.7% | 171.8, 173.1, 172.7 | 182.3, 182.3, 182.3 | 1.7% / 0.4% |
| 0.18 | 22.2% | 3.0%, 2.1%, 1.2% | 176.2, 173.2, 173.7 | 183.0, 182.6, 182.6 | 2.4% / 0.4% |
| 0.19 | 25.0% | 1.7%, 1.5%, 0.5% | 173.0, 174.8, 174.7 | 182.3, 182.3, 182.3 | 1.4% / 0.3% |

CPU measures the bridge as a percentage of a single logical processor. Browser main-thread figures are the share of elapsed time spent running tasks in each Chrome page. The initial CPU spike settled in all three builds. The third 0.19 window used 2.0 MiB more working memory than the baseline and 1.0 MiB more than 0.18. Its private memory was 122.9 MiB, compared with 121.4 and 122.1 MiB respectively. Run order, background load and runtime warm-up can affect these small differences.

| ZIP | Cruise | Approach | Quantum | Wala | Largest interval across all views |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0.13.1 | 182.3 | 182.3 | 182.3 | 182.2 | 185.8 |
| 0.18 | 182.6 | 182.5 | 182.2 | 182.1 | 186.5 |
| 0.19 | 182.4 | 182.5 | 182.2 | 182.1 | 183.8 |

The four phase columns show median milliseconds between mobile telemetry requests. No SDK gaps or interruptions occurred in these loopback runs. The simulated 0.19 SDK rates were 19.3–20.0 Hz. Its last three medians were 182.3, 182.1 and 182.2 ms for mining, search results and planner. The 0.13.1 Flight page lacks the adaptive landing and quantum views. The paired page spent 1.3% of main-thread time running tasks while showing Wala in quantum on both newer builds, versus 0.4% on the baseline's simpler Flight view. The Wala map measured 2.1% on both newer builds and 2.3% on the baseline. These results address polling stability and resource use under simulated load. They cannot measure game latency, graphics performance or iPhone battery use.

## 1.0 release candidate

The public baseline is still v0.13.1. These results apply to the local Windows candidate and its matching mobile client. Public release requires approval. The PC installation and live services were untouched.

### Initial candidate downloads (superseded)

| Windows x64 file | Bytes | SHA-256 |
| --- | ---: | --- |
| Starlemetry-Setup-x64.exe | 666,886,144 | `6bb107cee96fff39c3c15367cde2b5d5696fa906e9626f4037643f8b1fade0e4` |
| Starlemetry-Windows-x64.zip | 666,761,261 | `deec98925cd6e4eb67c2366e0686f96c8a60e520c7a6c5723000de969d251462` |
| Patch for model set `1b3f4391b707747ef13731b9e58033c72da2571e45c5ef2a75b86d4f7856c958` | 63,446,016 | `e05a6ba78c8c6e760c1514cafff69eb038aa4d67afaefcac0a8c7d179b1c68c0` |

Each file has a separate checksum. The Windows executables are unsigned. The updater selects a patch only for a matching model inventory. Use full setup or a fresh portable folder for the one-time transition from 0.13.1.

### Packaged and simulated checks

- The Windows suite verified the ZIP, 452 models, 237 mobile map assets, 32 control animations and 205 station comparisons. The app ran with temporary profiles and the official SDK simulator. Checks covered desktop, phone and tablet layouts, changing flight modes, deliberate commands, stale data, locked reconnection, recording, indexed replay, settings recovery and simulated update choices.
- A remembered 0.13.1 display reconnected with controls locked and no new code over local HTTPS and separately over direct WebRTC with a local Worker. The initial mobile build produced six public files. The release bundle adds one compatibility file for open 0.13.1 tabs. No Worker was deployed.
- Windows setup and patch matched all 469 packaged files. A damaged model was rejected. Verified 0.19 → 1.0 → 0.19 → 1.0 with the managed versions, retaining saved layouts, navigation, a flight and a remembered display. Repeated switching exposed a Windows file replacement failure. Setup now keeps a recovery copy and bounds retries for temporary file conflicts. A blocked file, a released lock, 40 rapid replacements and repeated rollback cycles passed on the final packages.
- Standard and scaled setup checks caught and corrected clipped version text and a crowded shortcut choice. The compiled forms passed the final layout and cancel checks. The separate setup lifecycle test used the shipping package resources with offscreen controls, temporary shortcuts, simulated registry and process calls. Installation, update handoff, launch target, canceled and approved rollback and removal passed.

### Update handoff

The 0.19 and 1.0 feed, coordinator and model inventory were identical. A separate test compiled those sources, extracted the verified 0.19 ZIP into a disposable directory and streamed the actual 1.0 patch and full setup files through simulated release responses. The startup preference, update prompt state, cancellation, duplicate request rejection, delayed shutdown and current-version check passed. An active connection, a recording or a failed save each prevented the launch. Declining launch released the maintenance lock. A modified download was rejected. Changing a model in the disposable copy selected full setup. Both successful paths reached the expected executable digest, source folder and parent process arguments once.

The process and HTTP boundaries were simulated. This test did not run the downloaded executable, change a real profile or publish a release. The first upgrade from public 0.13.1 remains manual.

### Mobile rollout verification

A 0.13.1 phone tab could pair before rollout and request its map for the first time afterwards. Reproduced a 404 for its original map URL against the initial local candidate. The release build now keeps that exact public map, SHA-256 32002362251827a9a9c83e688da724d3986a0fbd4dfba424caa80b176c42d835, alongside the new map. The thumbnail directory is shared. Verified the original app script, map and thumbnail bytes against the live 0.13.1 site. The seven staged assets contain no profiles or paired device data.

All four combinations of 0.13.1 and 1.0 phone clients and packaged PC builds loaded the map, decoded a thumbnail and displayed Wiley Flats on Wala in local Chromium and a Worker emulator. The original remembered device reopened locked without a pairing code after the PC upgrade and settings restore. The emulator verified both compressed map files and the shared thumbnail directory against their content addresses. Altered copies of the script, map and directory were rejected. The Windows package hashes and current phone code stayed unchanged. A second build without the previous directory retained the verified resources. Wrangler dry-run read exactly seven assets. The full paired-display suite also passed against the staged service, including permission changes, one deliberate simulator command, locked reconnect, layout persistence and unpairing.

### Performance against earlier builds

Same sustained loopback test as 0.19. The intervals are medians in milliseconds between local HTTPS requests. The CPU column measures one logical processor in the final 15-second parked window.

| ZIP | Parked | Cruise | Approach | Quantum | Wala | Maximum | CPU | Working / private MiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.13.1 | 182.3 | 182.3 | 182.3 | 182.3 | 182.2 | 185.8 | 0.7% | 172.7 / 121.4 |
| 0.19 | 182.3 | 182.4 | 182.5 | 182.2 | 182.1 | 183.8 | 0.5% | 174.7 / 122.9 |
| 1.0 | 182.5 | 183.0 | 182.6 | 182.6 | 182.5 | 185.0 | 1.8% | 174.0 / 123.1 |

The 1.0 bridge started at 25.3% and used 2.0%, 1.7% and 1.8% of one core in successive parked windows. PC and paired browser main-thread activity in the third window was 2.4% and 0.4%. The paired page used 2.1% while showing Wala in quantum and 3.3% on its map. These samples were higher than 0.19. SDK readings stayed at 19.3–19.8 Hz without gaps or interruptions. The mining layer, search and planner medians were 182.5, 182.5 and 182.4 ms. The baseline had simpler mobile views. Direct WebRTC rendering and network latency are separate from this local poll interval. No physical GPU, battery or in-game results are implied.

## 1.0 flight assistant and route sharing candidate

The published 1.0 Windows packages include the illustrated offline guide. The Windows executables are unsigned. The patch uses the same model inventory as above.

| Windows x64 file | Bytes | SHA-256 |
| --- | ---: | --- |
| Starlemetry-Setup-x64.exe | 667,422,720 | `121656fc50383e0714839573400001511bd7b55a8ae59b476b8f7e6e6fd38295` |
| Starlemetry-Windows-x64.zip | 667,297,526 | `20d7e7860115303b4c64350e7c694b24984f1eaad1d90e3a6acaa3ee4e477b8b` |
| Matching patch | 63,977,984 | `87f9fd905821e1192b36bec699379c7ca12d0780ef2573582cf61ff837cd6e54` |

The published mobile client has index SHA-256 7966ed264c68407ee25907cdbc5b59eb09696993a42998c368be5253a32e7379 and app script SHA-256 aef53dedb9bc97a918ad049f83edf8611a46551dfc5362c6476e5dc4331fd13d. Recreate it with the prior public map retained. The mobile interface uses the same route code as the PC.

### Verification of the follow-up changes

- The isolated Windows suite passed again on the illustrated ZIP, including local WebRTC and HTTPS pairing, advisory plans and the separate recipient profile. All 469 files matched the setup and patch. The installer and patch dialogs passed at 100% and 150% scaling. The installer test used temporary shortcuts and isolated folders.
- All 28 embedded guide images match the source screenshots. The documentation check verified 327 links across 28 documents and compared 54 screenshots against their staged website files. The gallery retained the original slide positions and added five images. The browser checks opened each new image under its topic at desktop and phone sizes. Captures use simulated data and the pairing illustration has no active invitation.

- The Windows suite passed on the flight assistant build. It exercised both pairing paths, session recovery, permissions, replay, offline help, editor changes, updates and settings transfers. After a final change to singular and plural route text and code wrapping, the setup, patch and portable ZIP matched across 469 files. The ZIP check verified all 452 models. The mobile catalog check covered 237 destinations and the original animation tracks for 32 globes.
- At a 2516 by 938 CSS pixel viewport the navigation bar started at (980, 20) and measured 556 by 50 on Flight, MFD, Combat, Star map and Deck. The header tests check every button at ten sizes from 320 to 2516 pixels wide. Recording checks cover thirteen widths including the breakpoints. The smaller graph stays visible at 1440 pixels.
- With isolated profiles the simulator covered readiness, alert priority and rearming with a speech stub, seat changes, manual stops, storage limits, comparison and cleanup. Cancel kept the files. Confirming removed only selected, unchanged recordings. The active writer, a read-only archive, settings and journal survived. No real recordings were deleted.
- A mobile plan with Wiley Flats, Area18 and Port Tressler was previewed on the PC. A separate, empty profile imported all three in order without the sender's saved places, favorites or notes. Invalid codes and conflicting edits left the current plan intact. The local Worker emulator also confirmed locked reconnect and no duplicate commands. On the illustrated ZIP both Chromium and WebKit passed simulated phone sharing, cancellation and denied clipboard access. The independent recipient preview accepted 12 distinct stops, rejected 13, duplicates, unknown entries, wrong data types and unsupported versions, then imported the three-stop route. The test intercepted the OS share sheet locally and sent no messages.
- A short loopback test compared the preceding mineables build with the flight assistant build. Both delivered 19.3–19.8 simulated SDK updates per second, with no gaps or interruptions. Median paired display request intervals were 182.6–183.2 ms before and 182.3–183.0 ms after. These are polling intervals, not Wi-Fi latency. No game, physical phone or battery measurements are implied.

The earlier flight assistant ZIP passed all 11 sustained loopback samples at 19.5–20.0 simulated SDK updates per second with zero gaps or interruptions. Median request intervals were 182.8 ms parked, 182.6 ms in cruise, 183.0 ms on approach, 183.8 ms in quantum travel and 183.1 ms at Wala. The longest measured interval was 185.9 ms. The final parked sample used 1.8% of one logical processor and 175.5 MiB working / 124.1 MiB private. See the 0.13.1 and initial candidate comparison above. Both Chromium and WebKit completed the phone route preview and independent recipient checks.

The illustrated ZIP sustained 19.5–19.8 simulated SDK updates per second in all 11 samples with no gaps or interruptions. Median request intervals were 182.6 ms parked and in cruise, 182.5 ms on approach, in quantum travel and at Wala, and 182.4 ms in the route planner. The longest interval measured 184.5 ms. The last parked sample used 2.8% of one logical processor and 175.4 MiB working / 124.0 MiB private. Browser and simulator ran on the same PC.

### Preview checks

- Local Pages preview `8137ddf317b9839423097b1463852cf4f5518d11` and wiki preview `fc508bdccea44a411c6d6113f42a3191dcce9998` are based on public revisions `9be27c6` and `62928b2`. All six website pages, 117 section links, download fallbacks, gallery and guide search passed at 320, 390 and 1440 pixels. The release history rehearsal covered later versions, small patches, stale content and incorrect checksums. The documentation check compares the README, wiki, guide and release assets. Follow the [site procedure](RELEASE-SITE.md) for every release.
- Keep the real Windows publisher prompt, Installed Apps integration, restart and removal on an isolated interactive Windows account separate from the test harness. Physical iPhone and tablet resume and in-game verification remain deferred.

## Publication and verification

Starlemetry 1.0 was published on 26 December 2026. The earlier milestone notes describe tests during development.

- **Windows.** GitHub marked `v1.0` as the latest stable release at commit `76bba088255c86fbfe9ad9a2c9d9cc93dde1fdbe`. The installer, patch, ZIP and all three checksum files downloaded from the public links matched the reviewed artifacts byte for byte. The three packages also matched their published SHA-256 values.
- **Upgrade.** In an isolated Windows profile, the public packages passed clean setup, upgrade from 0.13.1, patch and rollback checks. The 469 installed files matched the portable ZIP. The saved flight, profile, display and instrument settings survived. The remembered browser rejoined locked without a new code. The setup harness used temporary shortcuts. Interactive Windows registration, a physical phone or tablet and in-game flight remain separate hands-on checks.
- **Mobile.** All seven files on [mfd.starlemetry.com](https://mfd.starlemetry.com/) matched the release, including the map retained for existing tabs. The production pairing service connected two test browsers using a simulated flight. Checks covered a wrong code, a view-only session, an explicitly authorized command, map navigation, saved pairing, locked reconnect, permission changes and unpairing.
- **Website.** [Pages deployed](https://github.com/ianarsenault-tn/Starlemetry/actions/runs/51985182557) revision `8bf53d9ffb73819d0b8b52c4bf9c73cb9f606d3e`. The [release check](https://github.com/ianarsenault-tn/Starlemetry/actions/runs/51985173955) passed. All six pages and 117 section links passed the live check. Desktop and phone layouts loaded the installer link, guide search results and route preview on the public site.
- **Documentation.** The [wiki](https://github.com/ianarsenault-tn/Starlemetry/wiki) reached revision `fc508bdccea44a411c6d6113f42a3191dcce9998`. The published README, wiki chapters for routes, flight settings and recordings, [user guide](https://starlemetry.com/guide/) and [patch notes](https://starlemetry.com/patch-notes/) were checked against 1.0.

## 1.0.1 mobile landing and update checks

The mobile Flight view compares decimal frame counters numerically across digit boundaries. Verify approach, touchdown, duplicate frames, a genuine counter restart and values beyond the JavaScript safe integer range with **node checks/adaptive.cjs**. Reload a paired display in its existing browser to receive the change.

Use the [build guide](BUILD.md) with the public 1.0 ZIP, setup and corresponding mobile files. Check the smaller patch, fallback to full setup, cancellation, saved data, locked reconnect and the first map request from both versions of the mobile client. Keep a physical phone and in-game flight separate from browser and simulated telemetry checks.

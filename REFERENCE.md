# Starlemetry reference

For a packaged copy, start with the [install guide](docs/INSTALL.md) and [user guide](docs/USER-GUIDE.md). File preview instructions below apply to a developer checkout after [restoring the assets](docs/BUILD.md).

<img src="brand/Starlemetry-app.svg" width="80" height="80" alt="Starlemetry orbital mark">

Starlemetry is a free second-screen companion for Star Citizen Alpha 5.0.0 on Windows. It uses the [official CIG SDK sc-5.0.4](https://github.com/cig-oss/starcitizen-sdk/releases/tag/sc-5.0.4). This project is unofficial and independent. It is neither endorsed nor supported by Roberts Space Industries or Cloud Imperium Games.

## Browse the atlas

Open `Starlemetry.html` in Chrome or Edge. Leave the `Offline` folder beside it. Select **Destinations** and search for Port Tressler. For live telemetry, run **Starlemetry.exe** and select **Connect** in the top bar.

Drag or use arrow keys to rotate, scroll or pinch to zoom, and press **R** to reset. **F** toggles full screen. **Flyby** runs a camera pass. **Escape** leaves it. The lighting slider adjusts the sun. Space pauses animation and leaves live instruments running. The model viewer uses WebGL 2 with hardware acceleration.

## Explore the fleet

Select **Fleet** beside **Flyby**. Search for a name such as **Cutlass Black** or a class such as `RSI_Aurora_MR`. Drag the ship to rotate it, scroll to zoom or select **3D**, **Top** or **Side** to reset the camera. With the model focused, the arrow keys rotate it and + or − changes magnification.

Select **Edit layout** to set up instruments for the selected ship or vehicle. When connected, Starlemetry uses the ship reported by the game to load its model and layout.

The fleet browser includes 262 spacecraft labels across 107 base hull designs plus 53 ground, suit and gravlev entries on 40 original designs. Filter by **Ships**, **Ground** or **Gravlev**. The hologram points nose-up inside the shield ring. Select **Inspect** to rotate it. Editions with the same exterior can share a model. The [coverage notes](SOURCES.md#ship-models) distinguish the flyable roster from special editions, bundles and aliases.

## Connect to the game

1. Run `Starlemetry.exe` on the gaming PC. It opens a browser tab on a temporary local port. The launcher runs in the background. Reopen Starlemetry to return to the same session. The Windows release includes its own x64 runtime.
2. In Star Citizen, open **Options → Comms, FOIP, VR & Head Tracking**. Set **Game Telemetry** to **Yes** and **Local Services Access** to **Local Only**. For the optional performance readings, enable **Game Telemetry Debug Info**. Enable **Game Telemetry Actions** only if you want live controls. See [RSI’s setup instructions](https://developers.robertsspaceindustries.com/sc/sdk/5.0.0/telemetry/).
3. In the tab opened by Starlemetry, choose **Connect** and enter the **Game Telemetry Passphrase** copied from game settings. Never enter an RSI password. The local app uses the passphrase only to authenticate the SDK stream.
4. Move the tab to your second monitor. The display follows your surroundings on foot and switches to flight data when you take the pilot seat of a spaceship. Select **Live → Disconnect and return to atlas** to keep the launcher open. To quit, select **Exit** at the top right and confirm **Exit Starlemetry**. If recording, choose **Save & exit**. Closing just the browser tab leaves the launcher running.

If you see instructions to launch the executable instead of a passphrase field, you have the file-only version open. Use the tab opened by the launcher. If the game regenerates the passphrase, the client stops retrying the old value. Copy the new one into Starlemetry. No account, hosted service, external assets or telemetry storage is needed.

The exit request uses the same local session key as recording and connection controls. The launcher checks the recorder again when you confirm. A recording that started in a second tab requires a new confirmation. A storage error leaves the launcher open and offers **Cancel** or **Exit anyway**. On shutdown each connected dashboard stops receiving data. If the browser prevents the initiating tab from closing, it displays **Launcher closed**.

An in-app preview launched with `--tab --no-browser` shuts itself down after 60 seconds without a connected viewer. Reopen Starlemetry.exe for a fresh local address.

## Record your first flight

1. Connect using the Windows launcher. With Starlemetry focused, select **Diagnostics** or press **D**. Check that **Fresh frames** is increasing. The panel works on foot and in the pilot seat.
2. Select **Start recording**. Close the panel with **Escape** and check for the red **REC** timer. You can switch focus back to the game. The Windows bridge records independently of the browser.
3. For a first trip, fly from New Babbage to Port Tressler. Let alignment and quantum travel complete, deploy gear, land, and wait a few seconds after touchdown.
4. Select **REC** or press **D** in Starlemetry, then choose **Stop & save**. Check the frame count and duration in **Saved flights**. The game connection stays active until you choose to disconnect.
5. Select **Disconnect & replay** or **Replay**. Pause, scrub or change speed from 0.5× to 8×. **Jump to event** pauses at the selected sample. During replay, open **Diagnostics** to inspect the current sample or select an event. **Exit replay** returns to the atlas. Use **Connect** to start a new live session.

### What to check

- **Stream rate** measures distinct SDK updates over the last two seconds. The [normal rate](https://developers.robertsspaceindustries.com/sc/sdk/5.0.0/telemetry/) is about 20 Hz. **Frame age** measures time since the last new frame reached the bridge. This is independent of game rendering speed.
- **Repeated** counts duplicate [sequence numbers](https://developers.robertsspaceindustries.com/sc/sdk/5.0.0/api/sc-game-telemetry-v1/messages/frameheader/). The recorder skips them. The game can advance multiple sequence numbers between updates. **Gaps** counts pauses of 250 ms through 2 seconds between fresh deliveries to the launcher. This threshold is a Starlemetry diagnostic choice. A stopped stream or a pause over two seconds counts as one signal loss until new readings arrive.
- **Flight events** shows recent changes seen in the tab. A **Viewer gap** means the tab missed one or more distinct updates received by the launcher. The **Gaps** counter tracks pauses in the incoming stream separately. **Unmatched** filters for unique named quantum destinations without a catalog match. Compare **Record ID**, **Destination** and **Atlas match**. An unnamed target is a separate condition. A missing ETA, distance or radar return can be normal. Expand **Latest telemetry sample** for the selected fields.
- Replays rebuild events from the recorded samples and the current catalog. Older recordings use elapsed recording time when the launcher interval is absent. They can show events the live tab missed. Repeated frames are excluded, so their count is unavailable in replay. Manual camera and display choices are not recorded.

### Storage and recovery

If you previously used Downlink, launch `Starlemetry.exe` from now on. **Saved flights** includes old recordings under `%LOCALAPPDATA%\Downlink\Flights` with a **Downlink archive** label. Starlemetry reads them in place. Both the launcher and the offline viewer can replay the previous file format.

Recording is off by default. Starlemetry writes local, plain-text `.ndjson` files under `%LOCALAPPDATA%\Starlemetry\Flights`. Paste that path into File Explorer to manage or delete recordings. They stay there until you remove them. No recordings are sent to a remote service. Treat them as private because they reveal your ship and route. **Saved flights → Open file** also works in the offline HTML viewer without the launcher or game.

Files contain the start time, format and SDK version, source, relative sample times, SDK sequence and game time, launcher frame count and delivery interval, game and pilot state, ship type and name, location hierarchy, drive target and progress, selected instruments and signal interruptions. New recordings also include available local conditions, shield faces, ship health, power switches, operator and master modes, warnings, the active weapon preset and ready count, and countermeasure counts. Older files still open. Unrecorded fields remain unavailable. No passphrase, session token, account details, chat, inventory, or raw RPC data is captured. Each file stops at 180,000 fresh frames, about 128 MiB, or four hours, whichever comes first. At 20 Hz the frame cap is 2½ hours. The size cap can stop a detailed recording sooner. Start another recording to continue.

Recordings also include the available G meter, assist and boost states, individual weapon names and readiness, character vitals, exposure rate, tracked contract title, objective text, progress and deadline, and optional performance readings. Text from the game can identify a mission or location. Review files before sharing. Pinning only affects the display. Each recording can be replayed with a different layout. Older files can still supply estimates based on the samples they contain.

Short interruptions are preserved and the bridge retries automatically. An explicit disconnect, replacement connection, authentication or version error, or normal launcher exit ends the recording. Keep the launcher running. The recorder flushes once per second. After a crash or full disk, a partial file with complete samples can be replayed through the last readable sample. **Stop & save** is the preferred way to finish.

## How the view changes

| Game signal | Display |
|---|---|
| Menus, loading, passenger, or unsupported seat | Standby |
| Walking or in EVA | Location, outside temperature, gravity, breathability and pressure when reported |
| Already landed when you take the pilot seat | Preflight checklist and ship condition. **All systems** opens the detailed panel. |
| Ground or gravlev driver | Speed in km/h, heading, controls, power, vehicle health and class model when available |
| Mining or salvage operator | The seat mode, observed time in mode and any vehicle channels supplied by the SDK |
| Leaving the pad | Takeoff with radar height and vertical speed. Gear left down during the climb will not trigger approach. |
| Free flight | Current location and model, fuel, gear, speed and either radar and vertical speed or shield and vehicle health |
| Pilot selects gunnery or missile mode, or the ship reports a hit or incoming missile | Combat systems. A hit or missile warning keeps the panel visible for four seconds after it clears. |
| Quantum alignment or travel | Named target and model with spool and calibration, then reported ETA and distance |
| Current location changes to the resolved target after travel | Arrival for up to ten seconds. The location must confirm the change within eight seconds. Cooldown alone returns to free flight. |
| Gear deploying or down, or sustained low descent | Approach and landing instruments |
| Airborne to landed | Twelve-second touchdown summary followed by the on-pad systems display |
| No fresh sequence for over two seconds | Signal loss with the instruments cleared |

While flying, select **Ship systems** or **Landing instruments** to keep that panel open, then **Auto view** to release it. Landing and quantum travel take priority over the systems display. Select the sliders icon in the header for **Flight settings**. Instrument pins, action favorites, rendering quality, final approach focus and the optional portrait persist across sessions.

### Game actions

Press **A** to open the locked Action Deck. With fresh in-game telemetry, the authenticated receiver calls `ListTriggerableActions` for a read-only catalog. **Unlock live** refreshes the list and issues a control ticket for the current player context. The bridge checks the exact action ID, hold flag and duration, confirmation for high-impact operations and the current session before calling `TriggerGameAction`. The game applies its own filters and rate limits. A successful response acknowledges the request. State indicators continue to come from the telemetry stream.

The bridge enforces a minimum of 250 ms between requests and rejects overlapping holds of the same action. A zero duration omits `hold_ms`. The game handles the release of a timed press. The dashboard never queues or repeats a command. Stream interruption, stale frames, a game menu, a seat change or a new connection invalidate the control session. Locking cannot recall an already accepted command.

Favorites save in `action-pins.json` beside display preferences, or in browser storage for offline file mode. The flight recorder never stores control sessions or command requests. Replays are read-only. See [CIG game actions](https://developers.robertsspaceindustries.com/sc/sdk/5.0.0/telemetry/#game-actions) and the [SDK message definitions](sdk/sc/game/telemetry/v1/api.proto).

**Flight settings → Share Starlemetry** uses the fixed public website URL for the share sheet and clipboard. Sharing is independent of telemetry and the local launch address.

### Customize instruments

Press **I**, click a reading along the bottom of the display or choose **Flight settings → Customize instruments**. Select readings in the order you want to see them. Your pins occupy the first positions in the six-slot strip. The remaining positions follow the flight phase. Pin all six for a fixed layout. Remove a pin with **×** or choose **Reset to auto**. A dash means a reading is unavailable or an estimate needs more samples. A pinned reading keeps its place when the value is missing.

**Save for this ship** copies the shared layout. The **Layout** menu also supports preparing a ship in advance. Select **Use shared layout** and confirm to remove only that override. Resetting the pins leaves a ship-specific automatic layout.

The launcher saves ship class identifiers and ordered reading keys in `%LOCALAPPDATA%\Starlemetry\instruments.json`. The standalone HTML viewer uses separate local browser storage. If saving fails, the layout stays in the current tab. Live flights and replays use the same layout in the launcher.

| Category | What to look for |
|---|---|
| Flight | Current and peak G, cruise control, speed limiter, G-Safe, fuel, boost, gear, VTOL, heading and flight instruments. **Locked** follows the SDK's critical boost flag. **Bypassed** means boost is overriding G-Safe. |
| Combat | The weakest reported shield face, overall recharge in percentage points per second, estimated time to full, health, weapons and countermeasures. Select **Ready** in ship systems for the individual weapons. A weapon pin follows its numbered SDK slot if the ship or preset changes. |
| Mission | The tracked contract, current objective, visible objectives completed, countdown and time remaining after this jump. A negative value indicates that the jump would end after the deadline. Further travel and delivery still take time. The bridge keeps contract details for the reported revision and clears them on change or untracking. |
| Vitals | Character health, blood oxygen saturation, heart rate, core temperature, remaining food and hydration, radiation rate and local conditions. The SDK gives no unit for radiation and no suit-air countdown. |
| Vehicle | Speed in km/h, doors, locks, exterior lights, seat mode and elapsed mining or salvage time. Operator modes 7 and 11 start timers. A mode change or a signal gap over one second resets the timer. |
| Performance | Client and server FPS, ping, packet loss, GPU frame time and VRAM usage against the driver budget. The game refreshes debug statistics once per second. Individual values can be absent even with debug info enabled. |

Starlemetry flags **5 or fewer decoys** and **2 or fewer noise charges** as low. Empty dispensers and critical boost show a red warning. These warnings remain available even with all six positions pinned.

Hydrogen consumption is measured in percent of a tank per minute over 6–30 seconds of flight. Endurance assumes the observed burn continues. Shield recovery uses up to 2.5 seconds of overall charge history, starting again after a loss. A flat reading suppresses the projected time. Terrain closure is the rate at which radar height decreases over the last second. Rising ground can increase it even when vertical speed stays constant. It measures clearance over terrain directly below the ship. A ship change, interrupted stream or quantum jump resets the histories. Replays rebuild them in sample order.

### Animation

Choose **Flight settings → Animation** for this tab. The system's reduced-motion preference temporarily forces **Minimal**. All three settings keep readings, alerts and recording active.

| Setting | What changes |
|---|---|
| Minimal | Static alerts and instruments. Automatic model rotation stops. You can still rotate the model or start a flyby. |
| Immersive (default) | Startup sweep, panel transitions, hologram assembly, shield loss and recharge, missile brackets, system faults, quantum alignment, arrival, atmosphere entry and touchdown. |
| Cinematic | Longer scans, denser travel trails and a wider camera arc on arrival. |

A shield ripple follows a drop in the reported face level. A single bubble has no impact bearing. Animated alignment rings track spool and calibration. The arrival camera moves only after the location confirms arrival. The landing dial responds to descent through 20, 10 and 5 m and to the landed signal.

[Atmosphere profiles](studio/atmospheres.py) control the cloud layer in the model, flyby and orbital background. Delamar has no atmospheric glow or clouds. Adir retains a faint dust haze without clouds. Entry streaks also require a local density reading above zero and a moving, descending ship. The visual profile never changes a live instrument reading.

During recording, a short speed trace runs beside **REC** on wider screens. Open **Diagnostics** during recording or replay for the last 30 seconds of speed and event markers. Gaps in readings break the line. The live chart starts with the samples available in the open tab. The launcher keeps recording when the tab closes.

**Diagnostics → Flight debrief** shows cumulative drops in fuel, overall health and combat shield levels. Only adjacent readings from the same vehicle and seat within one second contribute. Refueling and repairs do not offset earlier drops. The current session starts when the tab observes data. Replay uses the whole recorded flight.

**Combat damage monitor** compares two seconds of overall shield and health readings, with per-face changes on supported directional shields. Missing channels, short history, vehicle changes and long gaps prevent comparisons. Weapon identification and impact location are unavailable. The label **Weapon details** refers to your own loadout.

### Landing instruments

- At 100 m radar height or below, **Focus below 100 m** replaces the trend with a larger descent dial and the difference from your configured alert. The switch releases above 115 m, on loss of radar or at the end of approach.

- The [official flight instruments](https://developers.robertsspaceindustries.com/sc/sdk/5.0.0/api/sc-game-telemetry-v1/messages/vehicleflightinstruments/) give vertical speed and height over terrain. The SDK provides no assigned pad range, lateral alignment or approach event. Starlemetry also recognizes a descent faster than 0.6 m/s below 1,500 m radar height sustained for 650 ms. Gear retraction or a sustained climb clears the view when appropriate. A station may have no radar return.
- **Est. to surface** divides radar height by descent rate. It appears only when recent height changes and vertical speed agree over at least 0.7 seconds, within 1,500 m and a 180-second horizon. It assumes constant descent and level terrain. A gap, climb or inconsistent reading hides it.
- The dial spans ±20 m/s. The number continues beyond that range. The 20-second graph scales automatically. Select **Descent alert** to set the dashed line from 1 to 10 m/s. The default is 4 m/s. A faster descent or retracted gear during descent triggers an advisory below 200 m, escalating below 50 m. The limit is a personal reference and cannot predict ship damage.
- **Altitude callouts** start muted. Select a local English voice or tones, then use **Play sample**. Without a local English voice, Starlemetry uses tones. During a live approach the cues play on downward crossings of 500, 200, 100, 50, 20, 10 and 5 m. Flight replays have no automatic sound.
- **Touchdown** displays the last airborne reading if it arrived within one second of contact. The sample age is shown in milliseconds. For up to 2.5 seconds from first contact, the summary ignores a brief loss of ground contact. Gear retraction, a climb above 8 m/s or a radar height more than 15 m above the contact reading releases the hold early. Open **Flight settings** to see up to five recent touchdowns, or jump to **Touchdown** in a replay. The reported speed is a sample before contact. Exact impact speed and force are unavailable.

### Ship systems

A spacecraft points up inside the shield ring. Ground vehicles use a three-quarter view. Click the ship or **Inspect** to open its larger 3D model. A change of ship or flight display closes the inspector. The [SDK vehicle message](https://developers.robertsspaceindustries.com/sc/sdk/5.0.0/api/sc-game-telemetry-v1/messages/vehiclestate/) supplies the internal class and display name. Starlemetry checks the class first, then known name aliases. If neither matches, **Generic hull** marks the placeholder and the shield readings still work. **Diagram only** means a model matched but graphics were unavailable. Ship health is an overall value. The model cannot locate hull damage, show the current paint or reproduce live component changes.

The [shield layout](https://developers.robertsspaceindustries.com/sc/sdk/5.0.0/api/sc-game-telemetry-v1/messages/vehicleshields/) follows the reported bubble, front and rear pair, or four faces. With no supported face layout the ring uses overall shield level when available. Power indicators show on or off, with minor and major warnings taking precedence. **Ready** counts weapons in the reported preset. Decoy and noise counts sum the available dispensers of each type. Turn off **Show defenses in combat** to keep the location view during combat.

[RSI’s quantum message](https://developers.robertsspaceindustries.com/sc/sdk/5.0.0/api/sc-game-telemetry-v1/messages/vehiclequantumtravel/) can omit any of the target, remaining duration or remaining distance. Missing readings appear as dashes. An unnamed or unmatched destination clears the old model. The resolver checks the reported record name and display label against names and aliases, then uses the current system to resolve duplicate gateways. A dedicated station model takes priority. A known surface destination keeps its name and displays the parent body from the [offline index](studio/surface-sites.json). For a jump to Wiley Flats, the dashboard shows Wala during alignment and travel. Returning to Wala alone cannot confirm arrival at Wiley Flats. The location hierarchy must identify the site. A shared name such as Outpost 54 needs a qualifying body or other unique match. New or localized names may need additional aliases.

## Coverage and verification

The [catalog and references](SOURCES.md) describe the 237 original models, including retired, preview and shared-name entries. Models are illustrative. Rotations, geography, structures and orbit backgrounds are artistic. The instruments use game values when connected.

Chrome rendered all 237 thumbnails and Blender 5.3.1 imported every GLB. The end-to-end test uses a local gRPC fixture compiled from the same official protobuf definitions. It exercises the real bridge and the browser through on-foot conditions, takeoff, shield layouts, incoming threats, alignment, travel, arrival, target changes, interruption, landing, stale frames and reconnects. A live Star Citizen flight confirmed on-foot telemetry, quantum travel and landing. Automated regression checks cover surface site matching, display scaling, telemetry timing and landing bounces.

## Local display settings

The authenticated loopback display endpoint stores rendering quality, final approach focus, portrait visibility and an optional 320 × 320 JPEG in `%LOCALAPPDATA%\Starlemetry\display.json`. The original screenshot is decoded locally in the dashboard. The recorder has no access to this preference. Offline file mode uses browser storage. Use **Remove portrait** to delete the saved crop.

## Station artwork references

The standalone developer gallery compares 94 station models with their earlier renders. The build commands below generate the gallery locally. It is excluded from the Windows package.

The reference filter separates 49 individually identified exteriors, 4 partial views, 1 retired station, 37 shared designs and 3 unverified Glaciem transit points. Those three points use navigation symbols. Port Tressler was reviewed separately. The **Sites** category is outside this review.

## Implementation

The main dashboard binds to IPv4 loopback. Browser API requests use a random per-launch key. The bridge uses the [official SDK](https://github.com/cig-oss/starcitizen-sdk/releases/tag/sc-5.0.4) on `127.0.0.1:2942` for telemetry, action discovery and individual user commands. It keeps the passphrase in process memory for reconnects and drops the session on disconnect. Request logging is disabled. Only the opt-in [flight recorder](bridge/FlightRecorder.cs) persists selected readings.

The [touchscreen server](bridge/TouchServer.cs) starts from **Pair device** or restores an unpaused saved pairing on the same network adapter, address and subnet mask. A separate HTTPS listener binds to the selected private IPv4 address and an assigned port. The QR contains the address. An eight-digit code expires after five minutes or five failures. One successful pairing grants a device a temporary token for vehicle data and MFD layouts. The PC can also allow the existing action calls. The listener checks the source subnet, paired address, request host, origin and token. With **Remember this device**, Windows protects a certificate, network settings, control preference and a verifier for the browser cookie. A new page gets a fresh session token with controls locked. **Pause sharing** keeps the pairing and **Unpair** revokes it. No firewall or certificate trust settings are changed. Tests use loopback.

The [profile loader](bridge/Pilot.cs) retrieves the public RSI citizen page only after **Load profile**. It accepts handles, verifies that the response matches, and stores selected text on the PC. It does not authenticate to an RSI account. Site markup can change. The telemetry handle is read through a separate local endpoint and omitted from frame JSON and recordings.

The Windows ZIP includes display files and models under Resources. For a developer checkout, keep the generated viewer, guide, review pages, Models and Offline folders beside the launcher. The standalone preview is an optional developer build.

### Logo and interface

The [orbital mark](brand/Starlemetry.svg), [horizontal logo](brand/Starlemetry-horizontal.svg), [transparent PNG](brand/Starlemetry.png) and [Windows icon](brand/Starlemetry.ico) are available separately. The horizontal logo is drawn as paths for dark backgrounds. The [app icon](brand/Starlemetry-app.svg) includes its own dark background. The launcher and HTML files embed their artwork.

The [shared palette](studio/palette.css) uses cyan for health, blue for shields, amber for cautions and coral for critical readings. The flight displays include text and values alongside the colors. Existing preview videos and the original naming study document earlier designs.

### Rebuild and check

See [the build guide](docs/BUILD.md) for source setup, the Windows package and the test commands.

If the logo or palette changes, rebuild the main viewer, then run `python -B studio/package.py`, `python -B studio/comparison.py` and `python -B studio/ship_previews.py`. Run `python -B studio/build_live.py` again to refresh the embedded hologram thumbnails before testing.

To update a ship, find its model key in [ship-references.json](studio/ship-references.json). The build reads public HoloViewer CTM references from `.build/ref/<key>.ctm`. For a fresh build, cache the corresponding `survey.url` there first. A `fitFrom` entry uses the referenced key instead. The 85X, command module and Mauler use hand-built geometry. The packaged viewer requires none of these inputs.

```powershell
python -B studio/scan.py 85x
python -B studio/build_live.py --assets
python -B studio/ship_previews.py
python -B studio/build_live.py
python -B checks/ship_models.py
python -B checks/fleet_viewer.py
```

Use one or more model keys in place of `85x`, or `--all` for a full rebuild. The second viewer build incorporates the refreshed ship thumbnails. The optional `python -B studio/ship_catalog.py --fetch` refreshes public vehicle metadata and regenerates the class index. Check the coverage report and map any new classes before rebuilding.

For destination model changes, run `python -B studio/planets.py --all` for all bodies or supply model stems such as `Bloom`. Use `python -B studio/orbitals.py` for all structures or pass a quoted catalog name. Then run `python -B studio/build_live.py --assets --thumbs` to refresh the offline cache, atlas and previews. The bundled three.js version is pinned in [studio/package-lock.json](studio/package-lock.json). The GLBs can be opened in Blender. The browser adds custom surface shading, light bloom, shadows and atmospheric effects at runtime.

To rebuild only the 94 reviewed models and regenerate the gallery, run these commands in order. The original renders in [studio/station-originals.json](studio/station-originals.json) stay fixed for comparison.

```powershell
python -B studio/orbitals.py --reviewed
python -B studio/build_live.py --assets --thumbs
python -B studio/comparison.py
python -B checks/station_review.py
```

For an optional Blender check with Blender on PATH, run `blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python checks/blender_import.py`. It runs in a new background process.

See the [CIG license](sdk/LICENSE), [notice](sdk/NOTICE), [trademark guidance](sdk/TRADEMARKS.md) and [source manifest](sdk/sources.json). The six SDK files are unchanged. The bridge, generated C# bindings, fixture, models and interface are local additions. The Three.js MIT license is embedded in the viewer. [gRPC .NET](bridge/notices/grpc-dotnet.txt) and [Protobuf](bridge/notices/protobuf.txt) notices accompany the bridge.

<img src="brand/Starlemetry-horizontal.svg" width="365" alt="Starlemetry">

# Starlemetry

A second-screen companion for Star Citizen on Windows. Track a jump, see how much shield you just lost and watch the landing instruments take over on approach. Save a layout for each ship or ground vehicle. Starlemetry loads it when you take the controls.

**[Download Starlemetry 1.0.3 for Windows x64](https://github.com/ianarsenault-tn/Starlemetry/releases/download/v1.0.3/Starlemetry-Setup-x64.exe)** · [Portable ZIP](https://github.com/ianarsenault-tn/Starlemetry/releases/download/v1.0.3/Starlemetry-Windows-x64.zip) · [Release notes and checksums](https://github.com/ianarsenault-tn/Starlemetry/releases/tag/v1.0.3)

[Install guide](docs/INSTALL.md) · [User guide](https://starlemetry.com/guide/) · [Features](docs/FEATURES.md) · [Screenshots](https://starlemetry.com/screenshots/) · [Wiki](https://github.com/ianarsenault-tn/Starlemetry/wiki)

![Simulated quantum travel to Wiley Flats on Wala in landscape Flight view](docs/screenshots/mobile-quantum.png)

## What's fixed in 1.0.3

- **Windows setup.** The installer creates its window before asking Starlemetry to close. The updated dashboard waits for confirmation, explains when Windows is waiting and blocks repeat launches while a request is pending.
- **Download recovery.** A brief file lock gets a second chance automatically. If setup cannot start, **Show file** can recheck the download and select it in Explorer. Opening a patch this way requires a managed installation and a separate **Install** click.

**Updating from 1.0.2?** Choose **Review** at startup or **Flight settings → Updates → Check now**. Choose **Download patch** if offered, save your flight and disconnect before **Install & restart**. If Windows does not open setup, use **Open release** and [follow the recovery steps](docs/INSTALL.md#update-or-remove). **Show file** is available for updates started in 1.0.3 or later. Your pairings, settings and flights stay on this PC. To stay portable, extract the new ZIP in a fresh folder.

[See the recovery screen during a simulated future update](docs/screenshots/update-recovery.png)

## What's new in 1.0

- **Start with Windows setup.** Launch from Start and choose **Get started**. [Review future updates](docs/USER-GUIDE.md#software-updates) at startup. Choose when to download and restart.
- **Use a phone in flight.** [Flight](docs/USER-GUIDE.md#navigate-on-a-phone-or-tablet) switches between cruise, landing and quantum. Lock a view, tune the warnings and keep the display awake on supported devices.
- **Build a cockpit for each vehicle.** Arrange up to [six pages of controls](docs/USER-GUIDE.md#organize-control-pages). Share a layout file and review the actions before you import it.
- **Plan a route.** Save favorites, find mining areas and [queue up to 12 stops](docs/USER-GUIDE.md#save-places-and-plan-a-trip) on either display.
- **Review your flight.** Press **Shift+B** during a recording. Use [Flight debrief](docs/USER-GUIDE.md#bookmark-and-review-a-flight) in replay to revisit the bookmark or a touchdown.

| Precision landing | Your flight plan | Control pages |
| --- | --- | --- |
| ![Mobile landing instruments](docs/screenshots/mobile-landing.png) | ![Saved destinations on the paired map](docs/screenshots/mobile-plan.png) | ![Organize MFD controls](docs/screenshots/control-pages.png) |

### Upgrading from 0.13.1

Save your flight and exit. Run **Starlemetry-Setup-x64.exe** under the same Windows account. Open Starlemetry from Start and reload the paired display in its original browser. Keep its site data and check your saved flights and layouts before retiring the old folder. To stay portable, extract the ZIP into a new folder. Controls reconnect locked. The patch download is for the in-app updater.

[Read the patch notes](https://starlemetry.com/patch-notes/) · [Reconnect your phone](https://starlemetry.com/guide/#pair) · [Back up and restore settings](docs/USER-GUIDE.md#back-up-and-restore-settings)

## Mobile Star Map and controls

**Take the Star Map into the cockpit.** Tap **Star map** on a paired phone or tablet to explore Stanton, Pyro and Nyx. Drag to orbit, pinch to zoom or search for a destination. Try **Wiley Flats** on Wala to read the site notes and set a personal waypoint. Choose your actual route in Star Citizen.

| Find a surface site | Inspect a station | Enable controls |
| --- | --- | --- |
| ![Wiley Flats selected on Wala on a phone](docs/screenshots/mobile-map.jpg) | ![Port Tressler in the mobile Star Map](docs/screenshots/mobile-station.jpg) | ![Steps to enable live controls from View only](docs/screenshots/mobile-help.jpg) |

- **Share a route.** Open **Star map → Plan → Share route** to copy the stops. Other players can paste the code and preview the route before loading it. Journal notes stay on your PC. [View route preview](docs/screenshots/route-preview.png)
- **Check readiness.** Open **Flight settings → Flight assistant** to review telemetry and phone access, enable voice warnings or automatic recording, or hide personal information while streaming.
- **Review saved flights.** Press **L** to compare up to six flights, delete selected recordings or clear all saved Starlemetry flights after confirmation. [View flight management](docs/screenshots/manage-flights.png)
- **Switch views in one tap.** Go straight from Combat to the map, the MFD or the larger Flight gauges. The PC also has a Deck shortcut. Use the chevron to collapse the bar.
- **Change permissions without pairing again.** Tap **View only** for help. On the PC, use **Flight settings → Sharing on → Allow game controls**. To send commands, enable **Game Telemetry Actions** in Star Citizen and choose **Unlock live** on the MFD or Combat panel. Turning permission off locks the device immediately.
- **Already paired through Starlemetry.com?** Run 1.0.3, keep the PC dashboard tab open and reload [mfd.starlemetry.com](https://mfd.starlemetry.com/) in the same browser. Keep your saved site data. The map works in View only.

[Mobile navigation](docs/USER-GUIDE.md#navigate-on-a-phone-or-tablet) · [Control permissions](docs/USER-GUIDE.md#enable-or-disable-phone-controls) · [Patch notes](https://starlemetry.com/patch-notes/)

## Animated MFD controls

Press **V** to open the Vehicle MFD. These controls work on your PC and on a paired phone or tablet.

![Starlemetry MFD with the landing gear down and exterior lights on, using simulated telemetry](docs/screenshots/mfd-lights.jpg)

- **Watch the landing gear move.** The strut folds and extends as the game reports gear travel. The button waits for movement to finish before accepting another tap.
- **Check the lights at a glance.** The icon glows when the exterior lights are on. The door panels, lock and speed limiter also follow telemetry, including changes made from the cockpit.
- **See when a command is accepted.** A radar sweep, docking clamps or a radio pulse acknowledge the request. Check the game for the outcome.
- **Keep your layout.** The 26 built-in actions have distinct icons that follow your button assignments on the PC and paired displays. For static indicators, choose **Minimal** on the PC or turn on reduced motion on your phone.

## Combat, power and flight instruments

Press **C** for [Combat & power](docs/USER-GUIDE.md#combat-and-power). Check which shield face took a hit, how many weapons are ready in your active group and which systems are switched on. The ship hologram and shield ring stay in view as readings change.

![RSI Perseus with a weakened left shield, power switches and an incoming missile alert in simulated flight](docs/screenshots/combat-power.jpg)

- **In flight**, select the compact strip for weapons, shield generators and engines. Switch states come from telemetry. For power allocation counts, use the in-game power panel.
- **On a touchscreen**, use the corners icon for larger controls in cockpit mode. Use the instrument bar to switch views. The sun adjusts brightness on your paired device.
- **In Flight settings**, use Flight, Display, Controls, Devices and Personalization to find the settings you need. Day and night remember separate brightness levels.
- **On the star map**, match location icons to the directory, select a destination to highlight it and zoom in to reveal more names.

| Compact flight display | Touchscreen cockpit mode |
| --- | --- |
| ![Power switches in flight above ArcCorp](docs/screenshots/compact-power.jpg) | ![Anvil Carrack touch controls in landscape](docs/screenshots/cockpit-mode.jpg) |
| **Flight settings** | **Day and night brightness** |
| ![Landing and instrument preferences](docs/screenshots/settings.jpg) | ![Brightness, motion and rendering options](docs/screenshots/display-settings.jpg) |

[Read the 1.0.3 patch notes](https://starlemetry.com/patch-notes/) · [See the controls on a phone](docs/screenshots/combat-power-phone.jpg)

## Record and replay a flight

Choose **Record** in the dashboard header or press **Shift+R** with Starlemetry focused. Choose **Stop & save** when finished. Open **Saved flights** with the play icon or **L** and select **Replay**. If still connected, **Disconnect & replay** ends live telemetry first. The player supports pause, scrubbing, speed changes and event jumps.

![Review recorded flight highlights and bookmarks](docs/screenshots/flight-moments.png)

**Bookmarks.** Mark a moment with **Shift+B** during recording. Open **Diagnostics → Flight debrief** in replay to revisit a bookmark or jump to the steepest touchdown, lowest shields, top speed outside quantum travel or peak load. Turn off minor system warnings independently on the PC and paired Flight display.

## Vehicle MFD and phone pairing

For a first pairing, choose **Starlemetry.com** on the PC and open the invitation in Safari or Chrome. Keep the PC dashboard open. The browser loads the interface and map directory over HTTPS. Models, recognized locations and commands travel directly between the devices. The offline option remains available.

![Starlemetry.com selected in Pair a device with Remember this device on and game controls off](docs/screenshots/mfd-pairing.jpg)

Press **V** to open the [Vehicle MFD](docs/USER-GUIDE.md#use-the-vehicle-mfd). Check speed, heading, shields, hull and fuel while keeping 12 touch controls within reach.

![Anvil Carrack vehicle MFD with simulated readings and 12 touch buttons](docs/screenshots/touch-mfd.jpg)

- **Pair a phone or tablet.** Choose **Flight settings → Pair device** on your PC. Keep Star Citizen on **Local Only**. On a trusted private network, [follow the pairing guide](docs/USER-GUIDE.md#pair-a-phone-or-tablet) to scan the QR code and enter the eight-digit code. The game passphrase stays on the PC.
- **Safari on iPhone.** Choose **Starlemetry.com** and scan the private QR code. Safari opens [mfd.starlemetry.com](https://mfd.starlemetry.com/) with a trusted certificate. Keep the dashboard tab open and allow local network access if prompted. No extra app, account or certificate profile is needed. If you see a certificate warning on this domain, stop. For an older IP address bookmark, choose **Unpair** on the PC and pair once with the new option. Your layouts stay saved.
- **Customize the buttons.** Choose **Edit layout** to assign actions, change labels, colors and hold times, or swap positions. Save a default or a multi-page layout for each vehicle class. Editing locks live controls.
- **Reconnect automatically.** Leave **Remember this device** checked and bookmark the MFD in the same browser. Use **Pause sharing** to temporarily stop access or **Unpair** to forget the device. Device sharing and game control permission are optional. After you enable controls and choose **Unlock live**, one tap can send a command immediately.
- **Load a public RSI profile.** [Look up a handle](docs/USER-GUIDE.md#load-an-rsi-profile) to show the pilot on the PC MFD. The paired display and flight recorder receive no profile fields.

## Action Deck and surface navigation

Press **A** to open the Action Deck. Connect from the deck and browse the controls Star Citizen reports for your session. Choose **Unlock live**, select an action, then press **Send to game**. The deck locks on a seat change or lost signal. Replay is read-only.

Press **M**, open a planet or moon, and use **All POIs** to show or hide its pins. Select a site to see its purpose, approximate coordinates and nearby landmarks where available. Zoom in to separate nearby names. The selected site stays highlighted in the directory and on the globe.

| Connect to the Action Deck | Explore ArcCorp |
| --- | --- |
| ![The locked Action Deck with connection steps](docs/screenshots/action-setup.jpg) | ![Area18 on ArcCorp with the All POIs switch and a surface distance estimate](docs/screenshots/area18.jpg) |

## Navigate the system

Press **M** to explore Stanton, Pyro and Nyx in 3D. Search for **Wiley Flats** to see its location on Wala, or select **Port Tressler** to browse the station’s facilities.

![Stanton map with a simulated jump from microTech to Wiley Flats and a personal waypoint in Lorville](docs/screenshots/star-map.jpg)

- **Follow your flight.** When connected, select **Follow** to see your current area and watch the map switch to your quantum destination. Time and distance appear when supplied by the game.
- **Plan your next stop.** Set a personal waypoint in gold while the game’s target stays cyan. The PC saves the plan and shares it with your paired display. Advance stops manually and set the course in Star Citizen.
- **Explore orbital markers and Lagrange points.** Select **Markers** for OM-1 through OM-6 or **Lagrange** for L1 through L5. Open any of the 27 indexed Lagrange stations from its point.
- **Find a POI.** Browse 531 surface locations and 60 facilities across 41 stations. Toggle **All POIs** to show or hide 489 approximate surface pins. Select a location for details, including nearby landmarks where available. Levski includes floor and service notes.
- **Find mining areas.** In **Star map → Mining**, filter 22 materials by system, gear and environment. Select a world or explore a belt at system level. These offline [SCMINER](https://scminer.rocks/data/ore-by-location) references cover 30 areas. Scan in game to find deposits.

The map uses the SDK’s named locations and schematic orbits. Reference points may be unavailable as jump targets. [Learn the map controls](docs/USER-GUIDE.md#navigate-with-the-star-map) or [read the patch notes](https://starlemetry.com/patch-notes/).

| Wiley Flats on Wala | Lagrange points around microTech |
| --- | --- |
| ![Wiley Flats in Follow mode](docs/screenshots/surface-map.jpg) | ![microTech and its five Lagrange stations](docs/screenshots/lagrange.jpg) |

## Before your first flight

- **Set up instruments before boarding.** Open **Fleet**, pick a ship or vehicle and select **Edit layout**. Pin up to six readings. Starlemetry loads that layout when you take the controls.
- **Start from the atlas.** Browse destinations, choose **Flyby** for a camera pass or select **Connect** to follow your game.
- **Control your ship.** Press **A** to browse the game’s available actions, then [unlock live controls](docs/USER-GUIDE.md#use-the-action-deck) to send an individual command.

![Origin M60 in quantum travel to Port Tressler above microTech](docs/screenshots/quantum.jpg)

*These screenshots use simulated telemetry. During a flight, move the pointer to the top edge for secondary controls or press **D** for Diagnostics.*

| Landing gear controls | Anvil HM6 Centurion |
| --- | --- |
| ![The locked deck with Landing gear selected](docs/screenshots/action-deck.jpg) | ![Updated Centurion hologram in Fleet](docs/screenshots/ground.jpg) |
| **Combat damage on an RSI Perseus** | **Final approach to Wiley Flats** |
| ![Shield and health changes over two seconds](docs/screenshots/combat.jpg) | ![Descent alert and radar height at 86 metres](docs/screenshots/approach.jpg) |
| **Origin M60 in the fleet browser** | **Mining in a MISC Prospector** |
| ![Origin M60 hologram](docs/screenshots/fleet.jpg) | ![Vehicle systems and time in mining mode](docs/screenshots/mining.jpg) |
| **Share Starlemetry** | **Touchdown help** |
| ![Public download link in Flight settings](docs/screenshots/share.jpg) | ![Last airborne vertical speed explained on the dial](docs/screenshots/touchdown.jpg) |

Browse **Fleet** to inspect spacecraft, ground vehicles and gravlevs. The [user guide](docs/USER-GUIDE.md) covers combat, mining and salvage, your optional local character portrait and the flight debrief.

## First flight

![Windows setup window with an optional desktop shortcut](docs/screenshots/windows-setup.png)

1. Download **Starlemetry-Setup-x64.exe** and choose **Install**. Choose **Open Starlemetry**. The launcher opens your dashboard in a browser.
2. Choose **Get started** for help. If you close the tab, open Starlemetry again to return to the running dashboard. Use **Exit** in the dashboard when you finish.
3. Move the tab to your second screen and press **F** for full screen.
4. Follow the [illustrated telemetry setup](docs/INSTALL.md#connect-to-star-citizen). Choose **Connect**, enter the game telemetry passphrase and select **Connect locally**. Look for **Live** and check that **Diagnostics → Fresh frames** increases.
5. Take the pilot seat and press **I** to view your layout. If this ship still uses the shared layout, choose **Save for this ship** to give it its own pins. Unpinned slots follow the current flight phase.

![Custom Cutlass Black instruments](docs/screenshots/ship-layout.jpg)

## Optional live controls

For instruments alone, leave **Game Telemetry Actions** off. To use live controls, enable it under **Options → Comms, FOIP, VR & Head Tracking** in Star Citizen, return to your character and choose **Unlock live** in the Action Deck. Select an available action, check its details and choose **Send to game**. Closing the deck locks it again.

## When you finish

Choose the **Exit** power button at the upper right and confirm **Exit Starlemetry** or **Save & exit**. This stops the launcher and leaves Star Citizen running. If the browser keeps the closed page open, close that tab. Closing a dashboard tab alone leaves the launcher running.

See [first launch](docs/INSTALL.md#first-launch), [shutdown and recovery](docs/INSTALL.md#close-starlemetry) and [troubleshooting](docs/INSTALL.md#troubleshooting) for step-by-step help.

## What stays on your PC

The launcher serves the dashboard on the gaming PC. Game controls start locked. Layouts and action favorites save locally. Recording is opt-in. Keep flight files private because they include your ship and route. The player guide is available offline in **START HERE.html** and **Flight settings**.

## Project status

Starlemetry targets Alpha 5.0.0 with the [official SDK sc-5.0.4](https://github.com/cig-oss/starcitizen-sdk/releases/tag/sc-5.0.4). Earlier in-game flights confirmed on-foot telemetry, quantum travel and landing. See the [release plan](docs/RELEASE-PLAN.md) for the separate simulator results for this build.

The [build guide](docs/BUILD.md) explains how to restore the model library from a release, rebuild and run the tests. The [technical reference](REFERENCE.md) covers flight logic, estimates, diagnostics and storage. See [model credits and sources](SOURCES.md), [third-party notices](docs/NOTICE.md), [SDK terms](sdk/LICENSE) and [trademark guidance](sdk/TRADEMARKS.md).

This project is unofficial and independent. It is neither endorsed nor supported by Roberts Space Industries or Cloud Imperium Games.

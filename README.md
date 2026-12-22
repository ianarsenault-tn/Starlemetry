<img src="brand/Starlemetry-horizontal.svg" width="365" alt="Starlemetry">

# Starlemetry

A second-screen companion for Star Citizen on Windows. Track a jump, see how much shield you just lost and watch the landing instruments take over on approach. Save a layout for each ship or ground vehicle. Starlemetry loads it when you take the controls.

**[Download Beta 3 Preview 3 for Windows x64](https://github.com/ianarsenault-tn/Starlemetry/releases/download/v0.1.0-beta.3.preview.3/Starlemetry-Windows-x64.zip)** · [Release notes and checksum](https://github.com/ianarsenault-tn/Starlemetry/releases/tag/v0.1.0-beta.3.preview.3)

[Screenshot gallery](https://ianarsenault-tn.github.io/Starlemetry/) · [Wiki](https://github.com/ianarsenault-tn/Starlemetry/wiki) · [Install guide](docs/INSTALL.md) · [User guide](docs/USER-GUIDE.md) · [Features](docs/FEATURES.md)

## New in Beta 3 Preview 3

- **Game Telemetry Action Deck** opens in Practice with **A**. Try a timed sensor ping, search by action name or ID, and star up to nine favorites. [Set up live controls](docs/USER-GUIDE.md#use-the-action-deck) to send a tap or supported hold from your second screen.
- **Vehicle holograms** have more accurate proportions and equipment on 31 designs covering 42 entries. Open **Fleet → Ground** or **Gravlev** and compare the Cyclone variants, inspect the ROC-DS operator seat or rotate the Centurion turret into view.
- **Share Starlemetry** in Flight settings lets you copy the public download and setup link or use your browser’s share menu. Your dashboard address and game data stay private.

![Origin M60 in quantum travel to Port Tressler above microTech](docs/screenshots/quantum.jpg)

*These screenshots show Beta 3 Preview 3 with simulated telemetry. During a flight, move the pointer to the top edge for secondary controls or press **D** for Diagnostics.*

| Action Deck in Practice | Anvil HM6 Centurion |
| --- | --- |
| ![Sensor ping selected with a 2.5-second hold](docs/screenshots/action-deck.jpg) | ![Updated Centurion hologram in Fleet](docs/screenshots/ground.jpg) |
| **Combat damage on an RSI Perseus** | **Final approach to Wiley Flats** |
| ![Shield and health changes over two seconds](docs/screenshots/combat.jpg) | ![Descent alert and radar height at 86 metres](docs/screenshots/approach.jpg) |
| **Origin M60 in the fleet browser** | **Mining in a MISC Prospector** |
| ![Origin M60 hologram](docs/screenshots/fleet.jpg) | ![Vehicle systems and time in mining mode](docs/screenshots/mining.jpg) |
| **Share Starlemetry** | **Touchdown help** |
| ![Public download link in Flight settings](docs/screenshots/share.jpg) | ![Last airborne vertical speed explained on the dial](docs/screenshots/touchdown.jpg) |

Browse **Fleet** to try a spacecraft, ground vehicle or gravlev. The [user guide](docs/USER-GUIDE.md) covers combat, mining and salvage, your optional local character portrait and the flight debrief.

## First flight

1. On your Windows x64 gaming PC, download **Starlemetry-Windows-x64.zip** under **Assets**. Right-click the ZIP, select **Extract All** and open the extracted **Starlemetry** folder. Keep **Resources** beside **Starlemetry.exe**.
2. Double-click **Starlemetry.exe**. Leave the launcher window open or minimized. The dashboard opens in your browser. If the tab is missing, use the full local address printed in the launcher.
3. Move the tab to your second screen and press **F** for full screen. Choose **Test flight** to try it without a game. Select **End test** before connecting.
4. Follow the [illustrated telemetry setup](docs/INSTALL.md#connect-to-star-citizen). Choose **Connect**, enter the game telemetry passphrase and select **Connect locally**. Look for **Live** and check that **Diagnostics → Fresh frames** increases.
5. Take the pilot seat, press **I** in the dashboard and choose **Save for this ship**. Pin up to six readings. Unpinned slots follow the current flight phase.

![Custom Cutlass Black instruments](docs/screenshots/ship-layout.jpg)

## Optional live controls

For instruments alone, leave **Game Telemetry Actions** off. To use live controls, enable it under **Options → Comms, FOIP, VR & Head Tracking** in Star Citizen, return to your character and choose **Unlock live** in the Action Deck. Select an available action, check its details and choose **Send to game**. Closing the deck locks it again.

## When you finish

Choose the **Exit** power button at the upper right and confirm **Exit Starlemetry** or **Save & exit**. This stops the launcher and leaves Star Citizen running. If the browser keeps the closed page open, close that tab. Closing a dashboard tab alone leaves the launcher running.

See [first launch](docs/INSTALL.md#first-launch), [shutdown and recovery](docs/INSTALL.md#close-starlemetry) and [troubleshooting](docs/INSTALL.md#troubleshooting) for step-by-step help.

## What stays on your PC

The launcher serves the dashboard on the gaming PC. Game controls start locked. Layouts and action favorites save locally. Recording is opt-in. Keep flight files private because they include your ship and route. The player guide is available offline in **START HERE.html** and **Flight settings**.

## Project status

This beta targets Alpha 5.0.0 with the [official SDK sc-5.0.4](https://github.com/cig-oss/starcitizen-sdk/releases/tag/sc-5.0.4). A live Star Citizen flight confirmed on-foot telemetry, quantum travel and landing.

The [build guide](docs/BUILD.md) explains how to restore the model library from a release, rebuild and run the tests. The [technical reference](REFERENCE.md) covers flight logic, estimates, diagnostics and storage. See [model credits and sources](SOURCES.md), [third-party notices](docs/NOTICE.md), [SDK terms](sdk/LICENSE) and [trademark guidance](sdk/TRADEMARKS.md).

This project is unofficial and independent. It is neither endorsed nor supported by Roberts Space Industries or Cloud Imperium Games.

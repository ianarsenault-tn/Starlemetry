<img src="brand/Starlemetry-horizontal.svg" width="365" alt="Starlemetry">

# Starlemetry

A second-screen companion for Star Citizen on Windows. Follow a quantum jump, check your ship’s condition and watch the landing instruments take over on approach. Pick the readings you want for each ship and Starlemetry loads them when you take the pilot seat.

**[Download the Windows beta](https://github.com/ianarsenault-tn/Starlemetry/releases)** · [Install guide](docs/INSTALL.md) · [User guide](docs/USER-GUIDE.md) · [Features](docs/FEATURES.md)

![Simulated flight to microTech](docs/screenshots/quantum.jpg)

## Get flying

1. Download **Starlemetry-Windows-x64.zip** from the release assets. Choose **Extract All** and double-click **Starlemetry.exe** inside the extracted folder. Windows x64, Edge or Chrome, and WebGL 2 are required. The ZIP includes the runtime and models.
2. Choose **Test flight** to explore without a game connection. For live data, follow the [telemetry setup](docs/INSTALL.md#connect-to-star-citizen). Use the telemetry passphrase only.
3. Press **I** in the dashboard. Choose **Save for this ship** and pin up to six readings. You can prepare other ships in the **Layout** menu. Unpinned slots follow your flight phase.

![Custom Cutlass Black instruments](docs/screenshots/ship-layout.jpg)

## What stays on your PC

The launcher serves the dashboard on the gaming PC. The app reads telemetry and never operates game controls. Layouts save locally. Recording is opt-in. Keep flight files private because they include your ship and route. The player guide is available offline in **START HERE.html** and **Flight settings**.

## Project status

This beta targets Alpha 5.0.0 with the [official SDK sc-5.0.4](https://github.com/cig-oss/starcitizen-sdk/releases/tag/sc-5.0.4). Automated checks exercise the browser and local launcher with synthetic SDK frames. A live Star Citizen flight is still unverified.

The [build guide](docs/BUILD.md) explains how to restore the model library from a release, rebuild and run the tests. The [technical reference](REFERENCE.md) covers flight logic, estimates, diagnostics and storage. See [model credits and sources](SOURCES.md), [third-party notices](docs/NOTICE.md), [SDK terms](sdk/LICENSE) and [trademark guidance](sdk/TRADEMARKS.md).

This project is unofficial and independent. It is neither endorsed nor supported by Roberts Space Industries or Cloud Imperium Games.

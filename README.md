<img src="brand/Starlemetry-horizontal.svg" width="365" alt="Starlemetry">

# Starlemetry

A second-screen companion for Star Citizen on Windows. Follow a quantum jump, check your ship’s condition and watch the landing instruments take over on approach. Pick the readings you want for each ship and Starlemetry loads them when you take the pilot seat.

**[Download the Windows beta](https://github.com/ianarsenault-tn/Starlemetry/releases)** · [Install guide](docs/INSTALL.md) · [User guide](docs/USER-GUIDE.md) · [Features](docs/FEATURES.md)

![Simulated flight to microTech](docs/screenshots/quantum.jpg)

## First flight

1. On your Windows x64 gaming PC, download **Starlemetry-Windows-x64.zip** under **Assets**. Right-click the ZIP, select **Extract All** and open the extracted **Starlemetry** folder. Keep **Resources** beside **Starlemetry.exe**.
2. Double-click **Starlemetry.exe**. Leave the launcher window open or minimized. The dashboard opens in your browser. If the tab is missing, use the full local address printed in the launcher.
3. Move the tab to your second screen and press **F** for full screen. Choose **Test flight** to try it without a game. Select **End test** before connecting.
4. Follow the [illustrated telemetry setup](docs/INSTALL.md#connect-to-star-citizen). Choose **Connect**, enter the game telemetry passphrase and select **Connect locally**. Look for **Live** and check that **Diagnostics → Fresh frames** increases.
5. Take the pilot seat, press **I** in the dashboard and choose **Save for this ship**. Pin up to six readings. Unpinned slots follow the current flight phase.

![Custom Cutlass Black instruments](docs/screenshots/ship-layout.jpg)

## When you finish

Choose the amber **Exit** power button at the upper right and confirm **Exit Starlemetry** or **Save & exit**. This stops the launcher and leaves Star Citizen running. If the browser keeps the closed page open, close that tab. Closing a dashboard tab alone leaves the launcher running.

See [first launch](docs/INSTALL.md#first-launch), [shutdown and recovery](docs/INSTALL.md#close-starlemetry) and [troubleshooting](docs/INSTALL.md#troubleshooting) for step-by-step help.

## What stays on your PC

The launcher serves the dashboard on the gaming PC. The app reads telemetry and never operates game controls. Layouts save locally. Recording is opt-in. Keep flight files private because they include your ship and route. The player guide is available offline in **START HERE.html** and **Flight settings**.

## Project status

This beta targets Alpha 5.0.0 with the [official SDK sc-5.0.4](https://github.com/cig-oss/starcitizen-sdk/releases/tag/sc-5.0.4). A live Star Citizen flight confirmed on-foot telemetry, quantum travel and landing.

The [build guide](docs/BUILD.md) explains how to restore the model library from a release, rebuild and run the tests. The [technical reference](REFERENCE.md) covers flight logic, estimates, diagnostics and storage. See [model credits and sources](SOURCES.md), [third-party notices](docs/NOTICE.md), [SDK terms](sdk/LICENSE) and [trademark guidance](sdk/TRADEMARKS.md).

This project is unofficial and independent. It is neither endorsed nor supported by Roberts Space Industries or Cloud Imperium Games.

# Install Starlemetry

Starlemetry runs on the same Windows PC as Star Citizen. The launcher reads telemetry and opens the dashboard in your browser. A second monitor is optional.

To use a phone or tablet, open **Flight settings → Pair device** on the PC after launch. The browser on the second device needs no app install. See **Pair a phone or tablet** in the User guide.

**View only** lets you use the instruments and Star map. For live buttons, enable **Allow game controls** under **Flight settings → Sharing on** on the PC. Turn on **Game Telemetry Actions** in Star Citizen, return to your seat and tap **Unlock live** on the MFD. You can change this permission without pairing again.

**Safari on iPhone.** Choose **Starlemetry.com** and scan the private QR code. Safari opens [mfd.starlemetry.com](https://mfd.starlemetry.com/) with a trusted certificate. Keep the dashboard tab open and allow local network access if prompted. No extra app, account or certificate profile is needed. If you see a certificate warning on this domain, stop. For an older IP address bookmark, choose **Unpair** on the PC and pair once with the new option. Your layouts stay saved.

Already extracted the ZIP? Start with [First launch](#first-launch). To finish a session, see [Close Starlemetry](#close-starlemetry).

**Upgrading from 1.0 or 1.0.1.** If **Preparing update** stays on screen, look for a Windows prompt or an open setup window. If neither appears, save your flight, choose **Exit** in the dashboard and run **Starlemetry-Setup-x64.exe** from the latest release under the same Windows account. Keep the original folder and your saved settings.

## Install from the Windows setup file

1. Close Starlemetry with **Exit** on the PC, saving any open recording. Use the same Windows account as before when upgrading.
2. Go to the [latest release](https://github.com/ianarsenault-tn/Starlemetry/releases/latest). Under **Assets**, choose **Starlemetry-Setup-x64.exe** for Windows x64. For a portable copy, use the ZIP instructions below.
3. Run setup, leave **Add a desktop shortcut** checked if you want one, and choose **Install**. Follow your Windows security policy. Starlemetry installs for your account.
4. Choose **Open Starlemetry**. Next time, open **Starlemetry** from Start. An old portable shortcut will still launch the old copy.

**Already using 1.0 or 1.0.1?** Open **Flight settings → Updates → Check now** or select **Review** when prompted at startup. Choose **Download patch** if available. Finish recording and disconnect before **Install & restart**. The installer adds Starlemetry to Start. To stay portable, extract the latest ZIP into a new folder instead.

Upgrading from **0.13.1** takes one manual installation. Choose **Starlemetry-Setup-x64.exe** even if you see a smaller patch in the download list. Your saved files stay under the same Windows profile. Leave the old folder in place until you have checked your new installation. Use patches through the in-app updater.

## Download and extract

1. On your gaming PC, make sure you have **64-bit Windows (x64)**, about **2 GB of free space** and a current version of **Edge or Chrome** with WebGL 2. The Windows package includes the runtime and 3D models.
2. Open the [latest Starlemetry release](https://github.com/ianarsenault-tn/Starlemetry/releases/latest) and expand **Assets**.
3. Download **Starlemetry-Windows-x64.zip**. The **Source code** archives are for developers. The small **.sha256** file is an optional checksum. See [Check the download](#check-the-download) if you want to verify the ZIP before opening it.
4. Open **File Explorer → Downloads**, right-click the ZIP and select **Extract All**. Choose a folder you can write to, such as **Documents**, then select **Extract**. Wait for extraction to finish.
5. Open the extracted **Starlemetry** folder. You should see **Starlemetry.exe**, **START HERE.html**, **Resources** and **Notices** together. Windows may hide file extensions. Look for **Starlemetry** with the type **Application**.

Keep these files together. To move Starlemetry, move the whole extracted folder. You can keep it outside the Star Citizen installation folder.

## First launch

You can check your version in the browser tab or at the top of **Flight settings**.

1. Open **Starlemetry** from Start or double-click **Starlemetry.exe** in the portable folder. You can do this before starting the game. **START HERE.html** opens this guide.
2. Look for the new **browser tab** showing the microTech atlas. Starlemetry runs in the background without a command window. Open the same app again to return to the dashboard if you close the tab.
3. Drag the tab to your second monitor. With the dashboard focused, press **F** to enter or leave full screen. The sliders icon opens **Flight settings**, where **Open the user guide** brings you back here.

![The simulator shows the starting atlas with Get started beside Flyby and Fleet. In normal use the top bar shows Connect.](screenshots/setup-atlas.jpg)

On a fresh profile, choose **Get started** below the planet name. You can connect to the game, pair a screen or choose **Restore settings** to review a backup from another PC. Skip setup to hide this shortcut. The checklist stays available in **Flight settings → Devices**.

Before connecting, you can explore **Destinations**, select **Flyby** for a camera pass or open **Fleet** to set up your instruments.

## Connect to Star Citizen

1. Start Star Citizen on the same PC. In the game, open **Options → Comms, FOIP, VR & Head Tracking**.
2. Set **Local Services Access** to **Local Only** and **Game Telemetry** to **Yes**. You can leave **Game Telemetry Actions** off for the dashboard. For **Server FPS**, **Ping** and other performance readings, set **Game Telemetry Debug Info** to **Yes**.
3. Copy the **Game Telemetry Passphrase** shown in the game. Keep it private. Never enter your RSI account password in Starlemetry.
4. In the Starlemetry tab, select **Connect** near the upper right. Paste the passphrase into **Game telemetry passphrase** and select **Connect locally**.

![The Game telemetry dialog with an empty passphrase field and the Connect locally button](screenshots/connect-locally.jpg)

**Check the connection.** Look for **Live** at the top of the dashboard. Move the pointer to the top edge to reveal **Diagnostics** or press **D** in the tab. If **Fresh frames** keeps increasing, data is arriving. Press **Esc** to close the panel.

**Take the controls.** Enter the game world. On foot, look for local conditions and vitals. Pilot a spaceship to see flight instruments or drive a ground vehicle to see driving information. The dashboard follows the vehicle and seat mode reported by the game.

**Personalize the display.** Open **Flight settings → Personalization**. To add a character portrait, paste a screenshot with **Ctrl+V** or select **Choose image**. Drag and zoom to frame your character, then select **Save portrait**. Turn **Show character portrait** off to hide it. Open **Display** to adjust brightness or enable **Night mode**. Choose **Economy** under **Rendering quality** if you want to reduce GPU use.

The [official telemetry guide](https://developers.robertsspaceindustries.com/sc/sdk/5.0.0/telemetry/) shows the game settings. Starlemetry uses the [CIG sc-5.0.4 SDK](https://github.com/cig-oss/starcitizen-sdk/releases/tag/sc-5.0.4) for Star Citizen Alpha 5.0.0.

**Optional controls.** Press **A** in Starlemetry. For live use, set **Game Telemetry Actions** to **Yes** in the same game settings, close the game menu and return to your character. Once connected, choose **Unlock live**, select an action and press **Send to game**. The deck starts locked every time you open it.

**Share with friends.** In **Flight settings → Share Starlemetry**, choose **Copy link** or **Share via…** where available. Friends can download the published Windows build and open the install guide on the public page.

## Close Starlemetry

1. Switch to the Starlemetry tab. Close any open panel with **Esc**. Select **Exit** at the far right of the top bar. On narrow screens it shows just the power symbol.
2. Choose **Exit Starlemetry** to disconnect every dashboard using this launcher and stop the launcher. If a flight is recording, choose **Save & exit** to finish the file first. **Cancel** keeps the session running.
3. Starlemetry stops. If your browser leaves a **Launcher closed** page open, close that tab with **Ctrl+W**. Star Citizen stays open.

![Exit confirmation during a recording with Cancel and Save and exit controls](screenshots/save-and-exit.jpg)

**To stay in the atlas**, select **Live → Disconnect and return to atlas** instead. This ends the game connection and keeps Starlemetry open.

**If you already closed the browser tab**, open Starlemetry again from Start or from the same portable folder. The running dashboard opens in a new tab. Choose **Exit** there.

## Next time you fly

Open **Starlemetry.exe** once, use the new browser tab and reconnect with the current game telemetry passphrase. The launcher keeps the passphrase in memory only during the connection. Saved ship layouts load automatically. To record, choose **Record** or press **Shift+R** in the dashboard. Repeat to save. Open **Saved flights** with **L** to replay.

## Troubleshooting

- **Waiting for Windows.** Look for an installer or Windows security prompt. You can cancel while setup is pending. If setup does not open within a minute, the app stays open. Retry or choose **Open release** and follow the full Windows setup steps. Follow your Windows security policy.

- **No executable or missing files.** Check the ZIP name and extract it fully. If only the offline atlas opens, launch **Starlemetry.exe** from the folder beside **Resources**.
- **Waiting.** Start the game and check that telemetry is enabled. Starlemetry retries automatically.
- **Check key.** Copy the current game telemetry passphrase and connect again. Regenerating the passphrase disconnects existing telemetry sessions.
- **Bridge offline.** Open Starlemetry again and use the new tab.
- **Blank planet or ship.** Check that **Resources** is intact and that the browser supports WebGL 2 with hardware acceleration enabled.
- **No ship instruments.** Check that you are piloting a spacecraft. On foot, the shared layout applies. Drivers and operators get vehicle readings when available. Press **I** to check the selected ship and its pins.

## Check the download

The Windows launcher and setup are unsigned. Windows may ask you to verify the publisher. Use the matching **.sha256** file for your download. Download it from the project release page and follow your Windows security policy if it is blocked. Open PowerShell in the download folder and run `(Get-FileHash .\Starlemetry-Setup-x64.exe -Algorithm SHA256).Hash`. For the portable ZIP, run `(Get-FileHash .\Starlemetry-Windows-x64.zip -Algorithm SHA256).Hash`. Compare all 64 characters with the checksum on the same release. If they differ, discard the download and get a fresh copy.

## Update or remove

The PC stores saved destinations, favorites and advisory stops in `navigation.json`. Paired browsers can read and update this plan even in View only. Touch layouts live in `workspaces.json` (older layouts in `mfd.json`) and an optional public RSI profile lives in `pilot.json` in the data folder below. Pairing codes and unlocked controls are temporary. **Remember this device** saves the connection under your Windows account. **Pause sharing** before taking the PC to a different network. Choose **Unpair** to remove access before uninstalling.

1. Select **Review** in the update notice or open **Flight settings → Updates** and select **Check now**. Use **Later** to keep flying. **Check at startup** is optional and checks GitHub for a stable release without sending your game or pairing data.
2. Read **Patch notes**. Choose **Download patch** to reuse matching models, or **Full installer** to replace the complete set. If model files have changed or are missing, download the full setup when offered. You can cancel a download.
3. Finish recording and disconnect from the game. When ready, select **Install & restart**. The verified installer will close the launcher, install and reopen Starlemetry. Connect to the game again. On a remembered display, reopen the same browser and address. You still need to unlock live controls.
   - If **Waiting for Windows** stays on screen, check the taskbar or press **Alt+Tab**. Cancel any prompt you cannot verify. Canceling the update keeps the current session open.
   - Updating from **1.0.2**? If setup fails to start, dismiss any prompt, use **Open release** to get the full installer and exit Starlemetry before running it. The following recovery option is available once you have 1.0.3.
   - If **Show file** appears, dismiss any previous prompt and select it to recheck the download and locate it in File Explorer. Save your flight and choose **Exit** in Starlemetry. Check the selected filename and version before opening the file and choosing **Install**. If the file is missing, changed or blocked, use the [latest full installer](https://github.com/ianarsenault-tn/Starlemetry/releases/latest) and follow your Windows security policy.
4. To switch back after a managed update, exit Starlemetry and open **Previous version** from the Starlemetry folder in Start. This option needs a previous installed build. It changes application files only.

**Portable use.** The built-in installer creates a Start menu installation. To stay portable, download the new ZIP instead, extract into a fresh folder and launch the new executable. Retain the old folder until you confirm the new copy works.

Press **Win+R**, enter `%LOCALAPPDATA%\Starlemetry` and press **Enter**. This folder contains layouts in `instruments.json`, the optional portrait and display settings in `display.json` and recordings in `Flights`. Back up this folder before changing it. If layouts fail to load, close Starlemetry and rename `instruments.json` in the original folder to start fresh. You can restore it later.

To uninstall, exit Starlemetry and choose **Settings → Apps → Installed apps → Starlemetry → Uninstall** in Windows. For the portable version, remove the extracted application folder. Your layouts, display settings, saved portrait and flights remain in the separate local data folder.

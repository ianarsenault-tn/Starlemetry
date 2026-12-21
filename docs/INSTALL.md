# Install Starlemetry

You need a Windows x64 gaming PC, Edge or Chrome with WebGL 2 and about 2 GB free for the download and extraction. The Windows ZIP includes the runtime, dashboard and 3D models. You can try it without starting the game.

## Download and launch

1. Open [Starlemetry Releases](https://github.com/ianarsenault-tn/Starlemetry/releases). Under **Assets**, choose **Starlemetry-Windows-x64.zip**. The automatic source archives are for developers. Access to the private repository requires a GitHub account with permission.
2. Right-click the downloaded ZIP, choose **Extract All** and pick a folder you can write to. Let extraction finish. Keep **Resources** beside the launcher.
3. Open the extracted **Starlemetry** folder and double-click **Starlemetry.exe**. Leave its console open. Your browser opens a local tab. If it doesn't, copy the address starting with `http://127.0.0.1` from the console.
4. Move the tab to your second screen. Select **Test flight** to verify the display. Use **Next phase** to skip ahead and **End test** to return to the atlas.

The beta launcher is unsigned. Only use a download you trust. The release includes a SHA-256 checksum for the ZIP. You can compare it with the result of `Get-FileHash .\Starlemetry-Windows-x64.zip` in PowerShell from the download folder. Follow your Windows security policy if the file is blocked.

## Connect to Star Citizen

1. On the same PC, start Star Citizen. Open **Options → Comms, FOIP, VR & Head Tracking**.
2. Set **Local Services Access** to **Local Only** and **Game Telemetry** to **Yes**. Leave **Game Telemetry Actions** off. Enable **Game Telemetry Debug Info** only if you want performance readings.
3. Copy the **Game Telemetry Passphrase**. In Starlemetry select **Connect**, paste it and select **Connect locally**. Never enter an RSI password. Keep your passphrase out of screenshots and recordings.
4. Enter the game. Press **D** with the Starlemetry tab focused and check that **Fresh frames** increases. Take the pilot seat of a spaceship to activate flight instruments.

The setup follows [RSI’s official telemetry instructions](https://developers.robertsspaceindustries.com/sc/sdk/5.0.0/telemetry/). This build targets the [CIG sc-5.0.4 SDK](https://github.com/cig-oss/starcitizen-sdk/releases/tag/sc-5.0.4) for Alpha 5.0.0. Compatibility with other versions can vary.

## If something looks wrong

- **No window or missing files.** Extract the full ZIP first. Open the executable from the extracted folder. Opening a page inside Resources directly skips the local connection.
- **The browser won't connect.** Use the current console address. Each launch chooses a new port. Keep the console open on the gaming PC.
- **Waiting for game or authentication failed.** Check telemetry in the game, copy the current passphrase and connect again. A regenerated passphrase replaces the previous one.
- **Blank models.** Check that the Resources folder is intact. Use an up-to-date browser with hardware acceleration and WebGL 2 enabled.
- **No ship layout.** Take the pilot seat and press **I**. Check the current ship in the Layout menu. Passengers, ground vehicles and walking use the shared layout. A dash means the reading is unavailable or still being calculated.
- **Layouts fail to load.** Close the launcher and back up `%LOCALAPPDATA%\Starlemetry\instruments.json` before renaming that file. Relaunch for a fresh shared layout. Restore your backup to recover the previous settings.

## Close, update or remove

Stop any recording with **Stop & save**, disconnect, then press **Ctrl+C** in the launcher console. Closing only the browser leaves the normal launcher running.

For an update, extract the new version to a fresh folder and launch it there. Layouts and flights stay under `%LOCALAPPDATA%\Starlemetry`. To uninstall, close Starlemetry and remove its extracted folder. Keep your local data or back it up before removing it separately.

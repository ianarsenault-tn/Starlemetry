# User guide

For your first session, open **Starlemetry** from Start or **Starlemetry.exe** in the portable folder and move the browser tab to your second monitor. The **Install** section of **START HERE.html** walks through each screen. With the dashboard focused, press **F** to toggle full screen.

Starlemetry runs in the background without a command window. If you close the tab, open Starlemetry again to return to the same session. To quit completely, choose **Exit** on the dashboard.

## Software updates

On the PC, use **Flight settings → Updates** to check for a stable release, read its notes, or turn **Check at startup** on or off. If you see an update notice, select **Review** or **Later**. Checking does not download an installer. You can continue using the installed version offline.

**Install an update.** Choose **Review** on the startup notice or open **Flight settings → Updates → Check now**. Select **Download patch** when offered. Starlemetry reuses your models if they match. Otherwise, choose the full installer. Save your flight, stop recording and disconnect from the game before choosing **Install & restart**. Check the new version in **Updates**, then reconnect.

**Upgrading from 1.0 or 1.0.1.** If **Preparing update** stays on screen, look for a Windows prompt or an open setup window. If neither appears, save your flight, choose **Exit** in the dashboard and run **Starlemetry-Setup-x64.exe** from the latest release under the same Windows account. Keep the original folder and your saved settings.

**Updates started in 1.0.2 or later.** After verification, **Waiting for Windows** means setup is starting. Look for a Windows prompt on the taskbar or press **Alt+Tab**. If you cannot verify the prompt, cancel it. Choose **Cancel** in the dashboard to stay on this version. If setup does not start within a minute, Starlemetry stays open. Retry or choose **Open release** for the full installer. An installer that arrives after cancellation or timeout cannot apply that update.

**Finish from File Explorer in 1.0.3 and later.** When you update from 1.0.2, use **Open release** for the full installer if setup does not open. On 1.0.3 or later, if you see **Show file**, dismiss any earlier Windows prompt and select **Show file**. Starlemetry checks the download again and selects it in Explorer. Save any recording, choose **Exit** in Starlemetry, then check the selected filename and version before opening it. Choose **Install** and then **Open Starlemetry**. If you use a portable copy and a patch cannot start, choose **Full installer** or **Open release**.

**Remembered displays.** Reload the phone or tablet in the same browser. Keep its site data. Controls reconnect locked.

**Portable and older versions.** The in-app installer creates a Start menu installation under your Windows account. To stay portable, extract the latest ZIP to a new folder. From 0.13.1, run **Starlemetry-Setup-x64.exe** once under the same Windows account.

Saved instrument layouts, paired device access and recordings stay in your Windows profile. The desktop remembers the descent warning threshold, callout settings, automatic combat view, animation preference and collapsed navigation. Set those choices once on the new build if your older version reset them at launch.

## Set up your first flight

On a new PC profile, select **Get started** in the atlas. Follow the steps to enable **Game Telemetry** with **Local Only** access. Choose **Connect to game**, enter the game telemetry passphrase on the PC and return to your character. The top bar changes to **Live** when readings arrive. The optional **Pair device** step opens the phone or tablet setup.

You can browse the atlas without connecting. Choose **Skip setup** to hide the shortcut. To open the checklist again, choose **Flight settings → Devices → Get started**.

## Back up and restore settings

1. On the PC, go to **Flight settings → Devices → Back up & restore**. Choose **Save backup**. Keep the dated **Starlemetry-settings** JSON file somewhere private. It includes your custom button labels and saved places.
2. On the same PC or a different PC, save any recording, disconnect from the game and finish any replay. Open **Back up & restore** and select **Choose backup**. On a new installation, **Get started → Restore settings** takes you there too.
3. Compare the current and saved settings. The list above the counts flags changes even if the totals are the same. Select **Cancel** to keep everything as it is. Only use a file you trust. **Restore & reload** replaces display and flight preferences, instrument layouts, action pins, MFD pages, saved places, favorites and route stops. It replaces all of these together, including empty lists.
4. Refresh any other open dashboards and paired displays. Review the restored controls before unlocking. If needed, choose **Review previous settings** to undo the last restore. The PC keeps one undo copy. Each successful restore replaces it.

A normal update keeps your existing pairing and files. No settings import is needed. Backups leave your portrait, pilot profile, local update preference, flight recordings and paired-device access on the original PC. They do not include the game passphrase or grant control permissions. Pair again when moving to another PC.

## Explore the atlas and connect

The dashboard opens on microTech. Select **Destinations** to find a planet, moon or station. Choose **Flyby** for a camera pass and press **Escape** to return to the atlas.

Select **Connect** in the top bar to link Star Citizen. Once **Live** appears, your location and flight phase control the view. During a quantum jump, the dashboard shows your destination and the available travel estimates.

Use the top bar to move directly between **Flight**, **MFD**, **Combat**, **Star map** and **Deck**. The highlighted icon shows your current view. The chevron collapses or expands the bar. Starlemetry remembers this choice in the browser. Save or cancel a layout edit before switching views.

Screenshots marked **Simulator** use sample readings to illustrate the instruments. In the game, the readings depend on your seat and the telemetry Star Citizen provides.

![Starlemetry displaying a simulated jump to Port Tressler above microTech](screenshots/quantum.jpg)

## Navigate with the star map

Press **M** in Starlemetry or select the orbit icon beside the Action deck. The map works before you connect. Press **Escape** or use the close button to return to the flight display.

1. Select **Stanton**, **Pyro** or **Nyx**. Drag to rotate the view and use the wheel, pinch gesture or **+** and **−** to zoom. **R** resets the camera. Select a model or its name to move closer. Use the path at the top to move back out.
2. Search across all systems with **/**. Try **Wiley Flats** to open Wala, or **Port Tressler** to explore the station. Press **Enter** to select the first match. Check the parent world or system when names repeat.
3. On a world, open **Nearby** for moons and stations, **Markers** for OM-1 through OM-6 or **Lagrange** for L1 through L5. Select a Lagrange point, then its station in the list. **Reference only** indicates geometry without an indexed station. These points may be unavailable as jump targets in the game.
4. Use **All POIs** at the top right of a planet or moon to show or hide its surface pins. The counter shows how many sites have coordinates. Icons in the list and on the globe identify categories such as mining, medical and security. Category labels are based on names and do not confirm current services. Rotate the globe to see the far side or zoom in to reveal more names. Selecting a site highlights it in both views. The switch stays in the same position as you browse other worlds in this tab.
5. Choose a pin or select a location in **POIs** to read its details below the map. A **Mapped** site rotates into view. Distances between sites follow an approximate surface arc. **Area only** sites open their world without a pin. **Interior** entries open their station. Try **Levski → POIs → Ore Refinery** for floor and service details. You can still look up locations and read details with pins off. Terrain and orbit spacing are illustrative.
6. Choose **Set waypoint** to replace the active stop. Select the gold waypoint to revisit it. Choose **Clear waypoint** to remove the last stop. If you have more stops, **Next stop** advances the list. Starlemetry never changes your route in the game.

When connected, select **Reported location** to focus on your last reported area. Choose **Follow** in the top bar to follow the quantum target during a jump and the reported area otherwise. Browsing, searching or closing the map turns Follow off. If the target is unknown it still appears by name. Cyan and gold arcs connect known locations in the same view. They show relationships only. Travel time and distance come from the game, and Starlemetry does not calculate a player position along the line. Replay uses recorded locations.

### Save places and plan a trip

1. Open a destination and select **Plan** in the upper left of the map. The sheet shows the selected location. Opening it pauses Follow so you can work on the place you chose.
2. Choose **Save place**. Open **Saved** and tap the star beside a location to add it to **Favorites**. Choose the name to reopen it on the map. Removing a saved place also removes its star. It keeps any planned stop.
3. Choose **Add stop** at a destination or use the plus button beside a saved place. The first of up to 12 different stops becomes the active waypoint. Use the arrows to reorder them and the cross to remove a stop. To keep your current waypoint and add another, use **Add stop**.
4. Select the gold waypoint to see the active stop. After you arrive, choose **Next stop** or use the arrow beside the waypoint. Stops advance only when you choose. Check jump access, fuel and the actual course in Star Citizen.

The PC saves up to 64 places, favorites and your route. A paired display can view and change them even when game controls are off. Updates appear within a few seconds while the map is open. If someone saves first or a connection drops, choose **Refresh** in Plan and check the saved result before editing again. If Plan is missing on a phone, update the PC and reload the paired browser. With an older PC, the phone waypoint lasts only for that tab.

**Share a route.** Open **Star map → Plan → Share route**. Choose **Copy route** and send the code in chat, or choose **Share** on a supported phone. The code contains only the ordered stops. Anyone with it can see those destinations. It contains no live position, pilot, device details or journal entries.

**Import a route.** Paste the whole code under **Import a route** on the same screen. Review the names in order. Choose **Use this route** or **Replace current route** to apply it to the PC and its paired display. This keeps your saved places and favorites. Close the window to cancel. If the route is rejected, check that both players have the same map version and the code includes up to 12 different destinations.

![Review Wiley Flats, Area18 and Port Tressler before replacing the current route](screenshots/route-preview.png)

**Exploration journal.** Select a destination on the PC, choose **Journal**, enter a note and select **Save note**. Search for a place or a word, then select a result to return there. Choose **Delete note** and confirm to remove it. The journal holds 256 notes of up to 1,200 characters on this PC. It stays separate from shared routes and settings backups.

![Location notes for Wiley Flats on Wala and a saved entry for Area18](screenshots/exploration-journal.jpg)

### Find mining areas

Open a planet or moon and switch on **Mineables** below **All POIs**. The area report lists materials by **Mining ship** (Prospector or MOLE), **Ground vehicle** (ROC or ROC-DS) and **Hand tool** (Multi-Tool). You can hide POI pins independently. Selecting a site keeps the report for its whole planet or moon visible. If a world has no report, choose a listed moon to see its own materials.

![Hadanite highlighted on Aberdeen in the hand tool section of the area report](screenshots/local-mineables.png)

1. Open **Star map → Mining** on your PC or paired display. Type a material or an area. Try **Hadanite** with **Hand tool** and **Stanton**, or **Gold** with **Mining ship** and **Pyro**. Choose **Ground vehicle** for ROC mining. Filter by **Worlds** or **Belts** to narrow the list.
2. Select a result to open its world or system. Choose **Show on map** to highlight matching areas. Opening a matching world turns on **Mineables** and highlights the search results in its report. Green **REF** labels mark matching worlds. An arrow on a parent points you to matching moons in **Nearby**. A belt report opens the system without a pin.
3. To save a world, select it and choose **Plan → Save place**. Browsing reports leaves your route alone. Open **Mining** again and select **Clear layer** to hide the highlights.

This offline selection covers 22 materials across 25 worlds and five belts in the SCMINER Alpha 5.0 directory. Coverage varies by system. An empty result means no matching report in this selection. Scan in Star Citizen for actual deposits. Resource locations can change with a patch.

When telemetry identifies a mining ship or rover, choose **Use ship** or **Use rover** to filter reports for that equipment. Look for **Your vehicle** in a local report. You can still switch filters manually. These suggestions use the reported vehicle or operating mode. Check your tools and scan in game before starting work.

## Use the action deck

![The Action Deck shows how to connect to Star Citizen before your first command](screenshots/action-setup.jpg)

1. In Star Citizen, open **Options → Comms, FOIP, VR & Head Tracking**. Set **Local Services Access** to **Local Only** and both **Game Telemetry** and **Game Telemetry Actions** to **Yes**. Close the game menu and return to your character.
2. Press **A** in Starlemetry or select the four-square icon. If prompted, choose **Connect locally** and enter the game telemetry passphrase. Use **Check again** after correcting a setting. When connected, the locked deck shows the non-combat actions reported by the [official SDK](https://developers.robertsspaceindustries.com/sc/sdk/5.0.0/telemetry/#game-actions). Opening it sends no command.
3. Search by name or action ID, or filter by category. Select the star to save up to nine **Favorites** on this PC. Favorites missing from the current list appear under **Unavailable favorites**, where you can remove them.
4. Choose **Unlock live**. The deck refreshes the list and clears your selection. Select a tile to see its name, ID and available readings. The slider appears only for actions that support a hold. The left end sends a tap. A timed press lasts up to 10 seconds and the game handles release.
5. Choose **Send to game** once. For actions such as ejecting or switching off power, check the warning and choose **Confirm** or **Cancel**. An unanswered confirmation expires. **Accepted** means the game received the request. Check the reported state or the game to verify the result. If a request is blocked, check your seat and mode. There is no automatic retry.

**Lock deck** stops live input and lets you keep browsing. Closing the deck, hiding the tab, changing seats, opening a game menu or losing telemetry also locks control. A command already sent may still take effect. To disable actions for all telemetry clients, turn off **Game Telemetry Actions** in Star Citizen.

Opening the deck leaves the controls locked until you unlock them. Replay is read-only.

![Landing gear selected in the locked Action Deck](screenshots/action-deck.jpg)

## Use the vehicle MFD

![Vehicle MFD with an Anvil Carrack and simulated readings](screenshots/touch-mfd.jpg)

Press **V** or choose **Flight settings → Controls → Vehicle MFD**. The Action Deck also has a Vehicle MFD button. The display shows heading, speed, radar altitude, vertical speed, shields, hull and fuel when available. On ground vehicles it shows km/h, door and lock states and boost. A dash means the game has not supplied that reading.

**Reading the buttons.** The landing gear folds as the game reports it moving. The light icon glows while the exterior lights are on. Door panels, locks and the speed limiter also follow telemetry, even when you operate them from the cockpit. A brief radar sweep or radio pulse means the game accepted a command. Check the game for the result.

![Landing gear down and exterior lights on in a simulated flight](screenshots/mfd-lights.jpg)

The icons follow your button assignments. Choose **Minimal** on the PC or use your phone's reduced motion setting to keep the state indicators without the animation.

For larger touch targets, press the four corners icon in the MFD header. **Cockpit mode** hides layout editing and uses full screen when the browser permits it. The lock indicator remains visible. Tap the inward corners to leave cockpit mode before editing. **Edit layout** is available from both the MFD and Combat views.

![Cockpit mode on a paired display with simulated readings](screenshots/cockpit-mode.jpg)

1. Check the vehicle name and lock indicator. **Landing gear** toggles up and down. For separate buttons, assign **Deploy gear** and **Retract gear** when the seat offers them. The gear control waits for movement to finish.
2. Choose **Edit layout**. Editing locks live commands. **All vehicles** sets your default. When Star Citizen identifies your vehicle, choose its class under **Save layout for** to make an override for that model.
3. Tap a position. Search by action name or ID, then choose **Assigned action**. Change the label and accent color. For actions supporting a hold, choose a press duration up to 10 seconds. Connect to the game to see its full list.
4. Drag an assigned button to another position, selecting it first on a touchscreen. You can also select **Move button**, change pages if needed and tap a destination. Occupied positions swap. **Clear** leaves an empty position.
5. Select **Save layout**. The other display refreshes the layout within a few seconds while its MFD is open. A change from another display locks live controls. **Cancel** discards your draft. **Reset layout** restores defaults or returns a vehicle to the shared layout when you save.

### Organize control pages

- Open **Edit layout → Pages**. Choose a page to rename it. Use the arrows to move it earlier or later. Each layout has up to six pages with 12 positions each.
- Choose a template and select **Add page**. Start blank, duplicate an existing page or use general, flight, industry or ground controls. Star Citizen determines which actions work in the current seat.
- Select **Done** to return to the editor, then **Save layout**. Use the arrows or page menu above the controls to switch pages. A single-page layout keeps the whole panel for your instruments.
- Set **Save layout for** to **All vehicles** for a shared default. Select a vehicle to customize it. Starlemetry loads its preset when you take the seat. An open draft stays with its original class if you change vehicles.
- If another display saves first, review its saved pages before reloading. **Back** keeps your draft open. Export it if you want to keep both versions.

With multiple pages, the MFD can suggest a page when you approach a landing, enter combat, mine or salvage. Use descriptive names such as **Landing**, **Combat**, **Mining** or **Salvage**, or choose the **Landing** or **Mining & salvage** template. Tap the suggestion to switch. If there is no combat page, the combat suggestion opens **Combat & power**. Suggestions never activate a game control or move buttons while you are using them.

### Share or import a layout

Choose **Edit layout → Pages → Export** to download **Starlemetry-layout.json**. The file contains page names, labels, colors, positions, action IDs and press settings. Review custom labels before sharing. It excludes pilot details, vehicle identifiers, pairing information, recordings and live permissions.

On the receiving display, choose the destination vehicle or **All vehicles**, then **Pages → Import**. Expand each page and check the actual actions under the labels. **Use these pages** replaces the draft. Select **Done → Save layout** to keep the changes. Importing a layout never unlocks or sends a command. An older paired client can only show the first page. Reload the paired page after upgrading the PC.

For live input, follow the [Action Deck setup](#use-the-action-deck). Check the active vehicle, choose **Unlock live**, then tap a button once. **A tap sends the command immediately.** Some commands, including eject and power off, require confirmation. Unavailable buttons cannot send anything. Only one control panel can have permission at a time. A menu, seat change or lost signal invalidates live controls. Check the game before repeating a command.

![Customizing the Carrack sensor ping button in the MFD editor](screenshots/mfd-layout.jpg)

## Combat and power

During takeoff, cruise and arrival, the **Combat & power** strip shows the power switches for weapons, shield generators and engines. Select the strip to open the full display.

![Compact power switches and weapon readiness in free flight over ArcCorp](screenshots/compact-power.jpg)

You can also press **C** on the PC, choose **Flight settings → Controls → Combat & power** or select **Combat & power** in the Vehicle MFD. Choose **Vehicle MFD** to return to your custom buttons.

![Combat and power with simulated RSI Perseus telemetry and a missile warning](screenshots/combat-power.jpg)

- **Power switches.** A cyan light and **On** mean the system has power. **Off** means the switch is off. A dash means the game supplied no reading. A fault can appear alongside either switch state. For allocated power PIP counts, use the in-game power panel. The [official SDK](https://developers.robertsspaceindustries.com/sc/sdk/5.0.0/api/sc-game-telemetry-v1/messages/vehiclepowerstate/) only reports switch states.
- **Defenses.** The shield ring follows the reported layout. A single bubble has no direction. Two faces show front and back. Four add left and right. The percentages measure shield strength and hull health. Watch the top of the panel for incoming missile, hit and proximity alerts.
- **Weapons.** Cyan slot numbers mark the active preset. The ready count applies to that group. The targeting section shows aiming preferences when available. Targeting PIPs refer to aiming indicators.
- **Power controls.** Available commands depend on your seat and the game. Choose **Unlock live**, select a command and check the confirmation before sending. The switch indicators follow telemetry.

On a paired display, tap the sun to cycle through 100%, 70% and 50% brightness for that session. On a phone, tap **Power**, **Weapons** or **Controls** below or beside the shield ring. Turn the phone sideways to keep the shield ring beside the selected tab. Controls appear only when actions are available. If you see **View only**, tap it for instructions. You can enable **Allow game controls** on the PC at any time.

![Paired phone in landscape with simulated Anvil Carrack shield readings](screenshots/combat-power-phone.jpg)

## Pair a phone or tablet

1. Leave Starlemetry running on the gaming PC. Connect both devices to the same trusted home network. Leave Star Citizen on **Local Only**. Keep the game passphrase on the PC.
2. Open **Flight settings → Pair device** on the PC. Choose **Starlemetry.com** and the PC adapter connected to your home router. Leave **Remember this device** checked to reconnect later. **Allow game controls** is optional and off by default. If you already paired with an IP address, select **Sharing on → Unpair** first. Your button layouts stay on the PC.
3. Choose **Start pairing**. Scan the QR code directly from the PC with your phone camera. It contains a private invitation. Keep the code and any screenshots private.
4. Open **https://mfd.starlemetry.com/** in your regular Safari tab. Keep the PC dashboard tab open. Allow local network access if prompted. No extra software or certificate profiles are required. **Stop if you see a certificate warning on this domain.**
5. Enter the eight-digit code within five minutes. Bookmark the page in your regular browser. One browser can pair at a time. Open the bookmark to reconnect. Controls start locked. Choose **Unlock live** only when ready to send commands.
6. On the PC, use **Flight settings → Sharing on → Pause sharing** to stop access without forgetting the device. **Resume** restores access. **Unpair** removes access and requires a new code next time.

**Waiting for your PC** means the browser is trying to reconnect. Open the PC dashboard, resume sharing and check Wi-Fi. On the Starlemetry.com connection you can tap **Try again** to reconnect sooner. A brief interruption keeps the pairing and locks the controls. Check the in-game result of any interrupted command before pressing it again.

**Forget this PC** removes the saved pairing from this browser after you confirm. If you have replaced your PC, reopen your bookmark and choose it on the waiting screen. To revoke access on the old PC, select **Unpair** there too. If the phone says **Pair again**, use a fresh invitation from the PC.

### Enable or disable phone controls

Tap **View only** on the phone for instructions. Pairing gives you instruments, layout editing and map access. The PC decides whether the phone can send commands.

1. On the PC, choose **Flight settings → Sharing on**. Turn on **Allow game controls**. If sharing is paused, open **Paired device** and choose **Resume**. No new pairing code is needed.
2. In Star Citizen, go to **Options → Comms, FOIP, VR & Head Tracking** and set **Game Telemetry Actions** to **Yes**. Close the game menu and return to your seat.
3. On the phone, choose **MFD** or **Combat**. Tap **Refresh** if shown, then **Unlock live**. Unlocking transfers command access from the previous display. Opening Flight or the map locks phone controls again.
4. To stop commands, turn off **Allow game controls** on the PC. A remembered device keeps this permission setting between sessions. It always reconnects locked.

### Navigate on a phone or tablet

![Wiley Flats on the paired Star Map with the device waypoint highlighted](screenshots/mobile-map-wide.jpg)

Choose **Flight** for adaptive instruments. Tap **Auto** at the top to open **Flight display**. Pick **Cruise**, **Landing** or **Quantum** to keep that view on this device. Tap the view name and choose **Auto** to resume following the flight. Switching tabs stays manual. Flight is read-only and leaving the controls locks them. When you return from another app, the display requests fresh readings. Check the vehicle and link controls again when ready.

- **Landing** shows radar altitude, vertical speed, gear and speed. The marker moves left as you descend. **To terrain · est.** appears only during a steady descent with consistent radar and vertical speed. It estimates time to zero radar altitude at the current rate, which may differ from time to the landing pad. At touchdown the display briefly shows the last vertical speed before contact and the age of that sample at contact.
- **Quantum** shows the destination, available travel time and distance, fuel and a 3D preview when a model matches. A surface target uses its parent world. An unknown destination can still show travel readings.
- **Flight warnings** can flag gear up during a low approach, high descent rate below 150 m and low hydrogen or quantum fuel. Adjust each warning in **Flight display**. These messages are advisory and never send commands.
- **Keep screen awake** is optional and applies across tabs while the page is visible. Check its status in **Flight display**. Device power settings may override it. Preferences stay in this browser when storage is available.

Choose **Star map** for the interactive map. Drag to rotate, pinch to zoom and tap a world or station to inspect it. In portrait orientation, use **Browse** or tap the search field to open the directory. Select **POIs** to read about a site. **Set waypoint** updates the same personal waypoint as the PC. Open **Plan** for saved places, favorites and advisory stops. Use the arrow icon to follow a recognized location or quantum target.

**How it connects.** Starting or reconnecting needs internet access. Cloudflare serves the interface and passes encrypted connection details between browsers. It can see connection metadata such as IP addresses, timing and a random room identifier. The pairing code, vehicle readings, layouts, models and commands travel directly over the encrypted WebRTC connection. While the map is open, the PC shares recognized map locations and quantum targets with available travel estimates. The first time you open the web map it downloads the viewer and directory. Reloading the page requires internet access again.

**Reconnecting.** Open [mfd.starlemetry.com](https://mfd.starlemetry.com/) in the same browser. The PC stores the pairing under your Windows account and the phone uses site storage. Clearing website data, using Private Browsing or changing the PC address can require pairing again. If the phone waits for the PC, check that the dashboard is open, sharing is enabled and both devices are on the same home network. Guest networks, VPNs and firewalls can block direct connections. Never forward ports.

### Offline pairing

Select **Offline · Local certificate** before starting pairing to use the original PC-hosted page without internet access. Only this option uses the local IP address and PC certificate. Safari may warn that it cannot verify the certificate.

1. Start pairing yourself on the PC. Keep both devices on your trusted home network. Scan the QR code directly from your PC.
2. Check the full HTTPS address on the iPhone against the one beside the QR code, including the numbers after the colon.
3. On the PC, expand **Local HTTPS certificate**. If Safari offers certificate details, compare its full **SHA-256 fingerprint** with the one on the PC. Ignore spaces, colons and letter case. Every digit and letter must match.
4. If the only warning is about trust and both the address and fingerprint match, you have verified the PC's certificate. You can continue to that page if Safari offers the option. Enter only the eight-digit pairing code. Keep the game passphrase on the PC.
5. If the fingerprint is missing, anything differs, or Safari blocks access, stop and use **V** on the PC. A local address alone cannot verify the server. Leave Safari's security settings enabled and never install a certificate profile to pair.

[How Safari checks certificates](https://support.apple.com/guide/iphone/iph1b914c6d4/ios)

**Offline bookmarks** depend on the same PC address, port and browser cookie. The PC renews the cookie for a year on each successful reconnection. Your browser can clear it sooner. For either method, turning off **Remember this device** makes the pairing temporary. It ends on exit, after two minutes without contact or after 12 hours at most. A disconnected temporary display can require a new scan.

If the page cannot load, check that the PC address is for your home network, both devices share the same subnet and the router allows devices to reach one another. Guest Wi-Fi often isolates devices. Keep the port private. Do not enable router port forwarding.

## Load an RSI profile

Open **Flight settings → Personalization → RSI profile**. Enter a public citizen handle or choose **Use my handle** while connected to your character. Check the name before selecting **Load profile**. Only this last step contacts the RSI website. You never need to enter your RSI password.

The PC saves a snapshot of the public display name, handle, citizen record, title, enlistment date and main organization when available. Load it again to refresh. **Remove profile** deletes the local copy. The saved identity appears on the PC MFD and stays separate from your portrait. It does not establish account ownership, access a private hangar or identify other players. The paired MFD and flight recorder receive no profile fields.

## Share Starlemetry

![The sharing panel in Flight settings with the public download link](screenshots/share.jpg)

Open **Flight settings → Share Starlemetry** beside the user guide. Choose **Preview** to see the download and setup page, **Copy link** to paste it into a chat, or **Share via…** to choose a sharing app if your browser supports it. If clipboard access is blocked, press **Ctrl+C** on the selected link. Sharing uses the public website. Your local dashboard address, passphrase, portrait, layouts and recordings stay private.

## Add a character portrait

1. In the game, frame your character’s face. Use **Windows+Shift+S** to capture a snip or use a screenshot you already have.
2. Open **Flight settings → Personalization** (labeled **Profile** on narrow screens). Press **Ctrl+V** or select **Choose image**. Choose a JPG, PNG or WebP up to 32 MB and 40 megapixels.
3. Drag the image or use the arrow keys to center the face. Adjust **Zoom** and select **Save portrait**. **Cancel** discards the preview.
4. Check the larger portrait beside **On foot** and the small image in the vehicle header. **Show character portrait** hides or restores both. **Replace image** changes the crop. **Remove portrait** deletes the saved image and leaves the original screenshot alone.

The launcher stores the 320 × 320 crop, visibility, rendering quality and final approach preference in `%LOCALAPPDATA%\Starlemetry\display.json`. The original screenshot stays in the browser during editing. Portraits stay out of flight recordings. The offline HTML preview has its own browser storage. A saved game character preset (`.chf`) contains customization settings and requires a separate renderer. Starlemetry accepts a picture of your character.

## Give each ship its own instruments

1. Focus the Starlemetry tab and press **I**, select any bottom reading or open **Flight settings → Flight → Customize instruments**.
2. With **Shared layout** selected, pin readings you want across the fleet. Existing pins from older versions become your shared layout.
3. When flying a ship for the first time, choose **Save for this ship** before changing its pins. That copies your shared pins into an independent layout. To prepare another ship, choose it from **Layout** or open **Fleet** in the atlas, select the ship and choose **Edit layout**. Select **Save layout** or change a reading.
4. Choose readings in display order. They fill the strip from the left. Select a pinned reading or its **×** to remove it. Pin it again to move it to the end. Unpinned slots adapt to the flight phase. Pin all six to keep them fixed.
5. Wait for the saved message and select **Done**. The right layout loads when you pilot that ship again, including after a restart. Replays in the launcher use the same layouts.

![A saved Cutlass Black layout with four pinned readings and two automatic slots](screenshots/ship-layout.jpg)

For example, try **Speed**, **Weakest face**, **Guns ready** and **Decoys** in a fighter. Set up a cargo ship with **Hydrogen**, **Est. H₂ time**, **Quantum fuel** and **Deadline in**. Leave the final two slots on Auto for both.

- **Shared layout** applies on foot and to ships without a saved layout. Changes to it leave saved ship layouts alone.
- **Reset to auto** clears the pins for the selected layout. A ship can keep six adaptive slots even when the shared layout has pins.
- **Use shared layout** followed by **Remove layout?** deletes only that ship’s override. It will follow shared edits again.
- **Switching ships** changes the strip immediately. An open editor stays on the layout you selected. The readings still come from the current ship.
- **Identification** uses the reported ship class and known aliases. Variants can have different layouts even when they share a model. Ships of the same class share one layout regardless of personal name. Unknown ships with a usable class code can save under that code. If identification is unavailable, the strip uses the shared layout.

## Read the flight deck

**Missing Server FPS or Ping?** If the live connection has no performance data, a setup notice explains how to enable it. In Star Citizen, go to **Options → Comms, FOIP, VR & Head Tracking** and set **Game Telemetry Debug Info** to **Yes**. These readings are independent of **Game Telemetry Actions**. The notice clears as soon as performance data arrives. If you dismiss it, hover over a blank performance instrument or press **I** and choose **Performance** for help.

If client FPS is already updating, the game is sending debug data. Ping needs a server connection and Server FPS can take longer to appear while the server sends its first statistics.

On a desktop display, move the pointer to the header to reveal Diagnostics, pause and full screen. Hover over the row above the six instruments for manual views. Keyboard focus also reveals these controls. The connection indicator, settings, Exit and active recording timer stay visible. **Live** indicates a game connection. **Replay** identifies a saved flight.

On foot, look for breathable air, gravity, temperature and vitals. Once you pilot a spaceship, the display follows takeoff, cruise, combat, quantum travel, approach and landing. Select **Ship systems** or **Landing instruments** for a manual view. Choose **Auto view** to release it. Quantum and landing transitions have priority over the systems panel.

Use **Ship systems → Inspect** to rotate the hologram. A single shield bubble has no directional hit information. An individual weapon pin follows its slot in the reported weapon list. Loadout changes can put a different weapon in that slot.

**Before takeoff**, check doors, locks, exterior lights, power, engines, gear and fuel. **All systems** opens the full power and weapons display. **Preflight** returns to the checklist.

**In combat**, the large bars compare shield and vehicle health with readings from two seconds ago. A change from 71% to 16% is a loss of 55 percentage points. The display also lists drops by shield face when available. A dash means the comparison needs more data. A hit warning does not identify ballistic or energy fire. **All systems** and **Damage monitor** switch between views.

![RSI Perseus showing a projectile hit and shield and health changes](screenshots/combat.jpg)

During alignment and quantum travel, the dashboard keeps the destination name visible. A jump to **Wiley Flats** shows **Wala**, the moon it sits on. Stations such as Port Tressler keep their own models. If the game reports an unknown or ambiguous name, the model clears. Open **Diagnostics** to compare **Destination** and **Atlas match**.

During descent, use radar height and vertical speed together. **Est. to surface** depends on consistent recent samples and cannot identify your assigned hangar. A touchdown reading is the last available sample before contact. The display holds that reading through a brief bounce so you can judge the landing.

Hover over a control in **Flight settings**, an approach or touchdown instrument, or a **Recent touchdowns** entry to see what it means. You can also use **Tab** to focus these items. For example, **Sample before contact** measures the time between the last airborne reading and the moment the game reported touchdown.

At 100 m of radar height the dial enlarges and shows your margin to the descent alert. It returns to the trend view above 115 m. Turn **Focus below 100 m** off in **Flight settings** to keep the 20-second trend in view.

![Origin M60 approaching Wiley Flats with a descent warning at 86 metres](screenshots/approach.jpg)

![Hover over the touchdown dial to see how the last airborne speed is measured](screenshots/touchdown.jpg)

### Choose flight warnings

Open **Flight settings → Flight** on the PC. On a paired display, open **Flight** and tap **Auto** or the locked view name. Turn off **Minor system warnings** to quiet equipment advisories on that display. Fault indicators remain visible on the power panel. The paired browser remembers its own choices.

The flight cue puts an incoming missile first, followed by major equipment or threat alerts. Approach warnings about gear and descent come before lower-priority advisories. Flashing and steady indicators of the same severity have equal priority. A reported hit does not identify the weapon.

On the PC, open **Flight settings → Flight → Flight assistant**. Select a readiness tile to connect telemetry, pair a display, review phone permissions or manage saved flights. The assistant shows PC authorization. Enable Game Telemetry Actions in Star Citizen and unlock the MFD separately to send commands.

![Readiness, automatic recording, voice warnings and privacy options on the PC](screenshots/flight-assistant.jpg)

**Voice warnings** are optional. Choose fuel below 15%, shields below 25%, hull below 50% or gear up during a low approach. Use **Play sample** to test your browser. A local English voice reads the warning or a tone sounds when no voice is available. Gear warnings require a descent below 150 m of reported radar height. Warnings pause during replay and rearm after recovery.

**Context & privacy** lets you turn off mining and MFD suggestions or enable **Streamer mode**. Streamer mode masks the pilot, locations, contracts and pairing information on the PC dashboard and prevents opening the map there. Turn it off to manage paired devices or use the map. It does not anonymize paired displays, recordings, files or other windows.

## Drive, mine and salvage

Open **Fleet**, filter by **Ground** or **Gravlev** and choose a vehicle. Select **Edit layout** to open its instrument settings. The vehicle readings appear when you take the appropriate seat in the game.

Select **3D** to see the vehicle from the front at an angle. Drag to inspect equipment, or choose **Top** or **Side**. Variants with the same exterior can share a hologram and still have separate instrument layouts.

![Anvil HM6 Centurion in the Ground filter](screenshots/ground.jpg)

![MISC Prospector with the mining mode timer and vehicle systems](screenshots/mining.jpg)

While connected, selecting a supported mining or salvage mode starts a timer. It counts time in that mode, including idle time. Leaving the mode, switching vehicles or losing the signal resets the timer. You may see the mode in a crew seat without vehicle instruments. The game controls which readings arrive. The SDK does not supply rock charge, laser intensity, ore yield or recovered material totals.

Press **I** and select **Vehicle** to pin speed in km/h, seat mode, mode time, doors, locks or lights. Vehicle layouts work like ship layouts. Select **Combat** for two-second shield and health changes.

## Finish a session

- **Stop recording and keep flying.** Choose **Stop & save** or press **Shift+R**. Look for **Flight saved**.
- **Return to the atlas.** Select the connection indicator labeled **Live**, then **Disconnect and return to atlas**. You can reconnect in the same tab.
- **Quit completely.** Select **Exit** at the top right, shown as a power symbol on smaller screens. Choose **Exit Starlemetry** or **Save & exit**. The launcher stops for all its tabs. If the browser shows **Launcher closed**, close that tab. Your game stays open.
- **If saving fails**, choose **Cancel** and check **Diagnostics → Saved flights**. **Exit anyway** closes the launcher without confirming a complete recording.

Closing the tab leaves Starlemetry running in the background. Open Starlemetry again to return to the same dashboard, then use **Exit** to close the app. On your next launch, use the new tab and connect with your current game telemetry passphrase.

## Tune the display

Press **?** on the PC dashboard or choose **Flight settings → Controls → Keyboard shortcuts** for the key reference.

Open **Flight settings** with the sliders icon. Select a section or focus its tab and use the arrow keys. Pairing, sharing and the guide are reachable from any section.

- **Flight** includes instrument layouts, descent alerts, altitude callouts, automatic combat view and recent touchdowns. Select **Play sample** to check the local voice or tone.
- **Display** includes animation, rendering quality and brightness. Choose **Minimal**, **Immersive** (default) or **Cinematic**. System reduced motion takes priority.
- **Controls** opens the Vehicle MFD, Combat & power or Action Deck.
- **Devices** manages the game connection and your paired display.
- **Personalization** manages your public RSI profile and optional local portrait.

![Flight settings and touchdown controls](screenshots/settings.jpg)

**Night mode** starts at 65% brightness, with a darker palette. Day starts at 100%. Set either brightness between 40% and 100%. Starlemetry remembers both levels and which mode you used on this PC. Monitor settings stay unchanged.

**Rendering quality** controls the 3D display. **Economy** reduces GPU use, **Balanced** is the default and **High** allows more detail on larger screens. This setting leaves telemetry and recording rates unchanged.

![Display settings with brightness, animation and rendering quality](screenshots/display-settings.jpg)

With Starlemetry focused, **F** toggles full screen, **R** resets the camera, **Space** pauses animation, **I** opens instruments, **V** opens the Vehicle MFD, **C** opens Combat & power and **D** opens diagnostics. **Escape** closes a panel. Pausing motion leaves live telemetry running. Drag a model to rotate and scroll to zoom.

## Record and replay

Open **Diagnostics → Flight debrief** while connected to see time airborne, jumps, combat, observed fuel use, shield and health losses, and touchdowns. Driving and work times appear when observed. A replay summarizes the entire saved flight, even when paused at the beginning. Cumulative losses can exceed 100 points when shields recharge between hits.

1. Connect to your character. In the dashboard header choose **Record** or press **Shift+R**. Look for the red recording indicator. Keep the launcher running. **D** opens detailed recorder statistics.
2. Choose **Stop & save** or press **Shift+R** again. Open **Saved flights** with the play icon or **L**. Choose **Replay** beside a flight. While connected, **Disconnect & replay** ends the live connection before playback.
3. Pause, scrub or change playback speed. Use **Jump to event** to inspect a landing or signal interruption. **Exit replay** returns to the atlas. Reconnect to resume live telemetry.

### Bookmark and review a flight

During recording, select **Mark** beside the red recording button or press **Shift+B** with the dashboard focused. You can also choose **Mark** in Diagnostics. Each flight can have up to 64 bookmarks. Wait for fresh telemetry before marking another moment. Stop and save before closing the launcher.

In replay, open **Jump to event → Bookmarks** or choose **Diagnostics → Flight debrief**. Select a bookmark to pause at that point. Gold ticks on the timeline show where you marked the flight. Bookmarks stay in the local flight file.

**Review a moment** opens the highest recorded speed outside alignment and quantum travel, the peak measured load, the lowest recorded shield level or the steepest observed touchdown. Only highlights with readings appear. Touchdown rate uses the last airborne sample before contact. The log records changes in the leading threat or major alert. A single warning can cover multiple impacts.

**Automatic recording** is off by default. In **Flight settings → Flight → Flight assistant**, enable **Record from the pilot seat** and choose a budget from 256 MiB to 8 GiB. A stable pilot seat starts a new recording. Leaving it for four seconds saves the flight. Stopping manually keeps it stopped until you leave the seat. Existing Starlemetry recordings count toward the budget. The launcher stops automatic recording at the limit and keeps your previous flights. Manual recording remains available.

**Compare recordings.** Open **Saved flights → Compare flights**. Select up to six completed recordings and choose **Compare selected** to review duration, landings, fuel use and combat losses. The comparison uses recorded changes in percentage points. It skips gaps over one second.

**Remove recordings.** In **Saved flights → Manage flights**, select individual entries and choose **Delete selected**, or choose **Delete all flights**. Review the count and size before choosing **Delete permanently**. Make a copy first if you want to keep a flight. Deletion also removes its bookmarks. It skips active, changed or inaccessible files, read-only Downlink archives and external files. It keeps your journal, settings, device pairings and current route.

![Select individual flights or choose Delete all flights before reviewing the confirmation](screenshots/manage-flights.png)

**Gaps** counts pauses of 250 milliseconds to 2 seconds between fresh updates. A longer pause counts as a signal loss. Skips in the game’s sequence numbers are common during normal flight. A **Viewer gap** means this browser tab missed an update the launcher received.

Recording starts manually unless you enable automatic recording. Flights under `%LOCALAPPDATA%\Starlemetry\Flights` contain your ship, route and selected telemetry. Treat them as private. Use **Open file** for a saved flight. The launcher keeps the passphrase in memory during the connection and excludes it from recordings and layouts.

To move your layouts to another PC, close both launchers and copy `%LOCALAPPDATA%\Starlemetry\instruments.json` to the same location on the new machine. Back up any existing file first. The standalone development HTML preview uses separate browser storage.

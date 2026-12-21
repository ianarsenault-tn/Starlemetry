# User guide

For your first session, open **Starlemetry.exe**, leave its launcher window open and move the browser tab to your second monitor. The **Install** section of **START HERE.html** walks through each screen. With the dashboard focused, press **F** to toggle full screen.

## Take a practice flight

Select **Destinations** and search for **microTech**. Choose **Test flight** for a 66-second simulation from walking to touchdown. Select **Ships** and then **Test this ship** to start paused on the pad in a particular ship. Press **Space** to resume or use **Next phase** to jump to combat, quantum travel or approach.

![Starlemetry displaying a simulated jump to microTech](screenshots/quantum.jpg)

## Give each ship its own instruments

1. Focus the Starlemetry tab and press **I**, select any bottom reading or open **Flight settings → Customize instruments**.
2. With **Shared layout** selected, pin readings you want across the fleet. Existing pins from older versions become your shared layout.
3. When flying a ship for the first time, choose **Save for this ship** before changing its pins. That copies your shared pins into an independent layout. To prepare another ship in advance, choose it from **Layout**, then select **Save layout** or change a reading.
4. Choose readings in display order. They fill the strip from the left. Select a pinned reading or its **×** to remove it. Pin it again to move it to the end. Unpinned slots adapt to the flight phase. Pin all six to keep them fixed.
5. Wait for the saved message and select **Done**. The right layout loads when you pilot that ship again, including after a restart. Test flights and replays in the launcher use the same layouts.

![A saved Cutlass Black layout with four pinned readings and two automatic slots](screenshots/ship-layout.jpg)

For example, try **Speed**, **Weakest face**, **Guns ready** and **Decoys** in a fighter. Set up a cargo ship with **Hydrogen**, **Est. H₂ time**, **Quantum fuel** and **Deadline in**. Leave the final two slots on Auto for both.

- **Shared layout** applies on foot and to ships without a saved layout. Changes to it leave saved ship layouts alone.
- **Reset to auto** clears the pins for the selected layout. A ship can keep six adaptive slots even when the shared layout has pins.
- **Use shared layout** followed by **Remove layout?** deletes only that ship’s override. It will follow shared edits again.
- **Switching ships** changes the strip immediately. An open editor stays on the layout you selected. The readings still come from the current ship.
- **Identification** uses the reported ship class and known aliases. Variants can have different layouts even when they share a model. Ships of the same class share one layout regardless of personal name. Unknown ships with a usable class code can save under that code. If identification is unavailable, the strip uses the shared layout.

## Read the flight deck

On foot, look for breathable air, gravity, temperature and vitals. Once you pilot a spaceship, the display follows takeoff, cruise, combat, quantum travel, approach and landing. Select **Ship systems** or **Landing instruments** for a manual view. Choose **Auto view** to release it. Quantum and landing transitions have priority over the systems panel.

Use **Ship systems → Inspect** to rotate the hologram. A single shield bubble has no directional hit information. An individual weapon pin follows its slot in the reported weapon list. Loadout changes can put a different weapon in that slot.

During alignment and quantum travel, the dashboard keeps the destination name visible. A jump to **Wiley Flats** shows **Wala**, the moon it sits on. Stations such as Port Tressler keep their own models. If the game reports an unknown or ambiguous name, the model clears. Open **Diagnostics** to compare **Destination** and **Atlas match**.

During descent, use radar height and vertical speed together. **Est. to surface** depends on consistent recent samples and cannot identify your assigned hangar. A touchdown reading is the last available sample before contact. The display holds that reading through a brief bounce so you can judge the landing.

## Finish a session

- **Stop recording and keep flying.** Press **D**, choose **Stop & save**, then look for **Flight saved** and close the panel.
- **Return to the atlas.** Select the connection indicator labeled **Live**, then **Disconnect and return to atlas**. You can reconnect in the same tab.
- **Quit completely.** Select **Exit** at the top right, shown as a power symbol on smaller screens. Choose **Exit Starlemetry** or **Save & exit**. The launcher stops for all its tabs. If the browser shows **Launcher closed**, close that tab. Your game stays open.
- **If saving fails**, choose **Cancel** and check **Diagnostics → Saved flights**. **Exit anyway** closes the launcher without confirming a complete recording.

Closing a browser tab alone leaves the launcher running. Use its address to reopen the dashboard, or press **Ctrl+C** in the launcher window to shut it down. On your next launch, use the new tab and connect with your current game telemetry passphrase.

## Tune the display

Select the sliders icon for **Flight settings**. Choose **Minimal**, **Immersive** (default) or **Cinematic**. Reduced motion in the operating system takes priority. Set the descent alert, test optional altitude tones or a local voice, and choose whether combat opens the defenses view. These controls apply to this tab. Ship layouts persist separately.

With Starlemetry focused, **F** toggles full screen, **R** resets the camera, **Space** pauses a test or animation, **I** opens instruments and **D** opens diagnostics outside a test flight. **Escape** closes a panel. Pausing motion leaves live telemetry running. Drag a model to rotate and scroll to zoom.

## Record and replay

1. Connect to the game, press **D** and check **Fresh frames**. Select **Start recording** and look for the red **REC** timer. Keep the console open.
2. Select **REC** or press **D** and select **Stop & save**. Open **Saved flights**. **Disconnect & replay** ends the live connection.
3. Pause, scrub or change playback speed. Use **Jump to event** to inspect a landing or signal interruption. **Exit replay** returns to the atlas. Reconnect to resume live telemetry.

**Gaps** counts pauses of 250 milliseconds to 2 seconds between fresh updates. A longer pause counts as a signal loss. Skips in the game’s sequence numbers are common during normal flight. A **Viewer gap** means this browser tab missed an update the launcher received.

Recording starts only when requested. Flights under `%LOCALAPPDATA%\Starlemetry\Flights` contain your ship, route and selected telemetry. Treat them as private. Use **Open file** for a saved flight. Back up a flight before deleting its file in File Explorer. The launcher keeps the passphrase in memory during the connection and excludes it from recordings and layouts.

To move your layouts to another PC, close both launchers and copy `%LOCALAPPDATA%\Starlemetry\instruments.json` to the same location on the new machine. Back up any existing file first. The standalone development HTML preview uses separate browser storage.

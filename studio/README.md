# Starlemetry · Stanton

This page describes the preserved Stanton preview. For the 237-model viewer and telemetry launcher, see [Starlemetry](../README.md). The preview embeds the four animated models, works offline in a WebGL 2 browser and needs no installation. The optional 24-second film is a silent 1080p preview.

This independent concept is unaffiliated with RSI and Cloud Imperium Games. The worlds are original artistic interpretations. Terrain, lights, cloud shapes, rotation rates, camera distances and travel values are illustrative. This build does not read game state, request credentials or send commands.

## Controls

| Control | Effect |
| --- | --- |
| Select a planet or press 1–4 | Switch planets in order of distance from Stanton |
| Drag or use the arrow keys | Rotate the planet |
| Wheel, pinch or plus and minus keys | Zoom |
| Sun slider and cloud button | Change lighting and toggle the high cloud layer |
| Flyby | Run a 17-second camera pass, with Escape to leave early |
| Quantum view | Start a simulated jump countdown for the selected destination |
| Play or pause | Toggle animation and the simulation clock |
| F and R | Toggle full screen and reset the camera, respectively |

## How the models work

[planets.py](planets.py) builds spherical terrain and weather fields from procedural noise. Each glTF 2.0 binary contains a relief mesh, a separate transparent cloud shell, 4096 × 2048 material maps and two rotation tracks. The animations loop over 240 seconds. The viewer drives the rotations itself so the camera and motion controls remain independent.

[renderer.js](renderer.js) reads the embedded meshes and textures, then uses WebGL 2 and GLSL for sunlight, relief, highlights, cloud shadows, the atmospheric rim and night lights. The rendering effects belong to the viewer. Generic GLB applications will display their own lighting. [viewer.js](viewer.js) manages the interface, simulated journey and camera. The main display targets 30 frames per second and the flyby targets 60. Actual performance depends on the device.

## Rebuilding

The build uses Python 3, NumPy, Numba, SciPy, Pillow, Playwright and Chrome. The film also uses FFmpeg with libx264. Set the CHROME environment variable if Chrome is installed elsewhere. From the project root, run the following commands to regenerate the files.

```powershell
python -B studio/planets.py
python -B studio/package.py
python -B studio/film.py
```

The model and packaging scripts replace generated outputs. The film command preserves an existing MP4. Choose a fresh film output path in [film.py](film.py) when making another cut.

## References

The [Stanton system entry](https://robertsspaceindustries.com/galactapedia/article/RX3lKBA3dq-stanton-system) and [RSI system guide](https://robertsspaceindustries.com/en/comm-link/spectrum-dispatch/13141-Galactic-Guide-Stanton-System) informed the four planet types and their setting. Additional references cover [microTech's weather](https://robertsspaceindustries.com/en/comm-link/transmission/17375-Travelers-Guide-To-The-Galaxy-MicroTech), [Orison](https://robertsspaceindustries.com/galactapedia/article/V7dgN8Pkrm-orison), [Hurston](https://robertsspaceindustries.com/galactapedia/article/0Qlx4dQnxL-hurston-stanton-i) and [ArcCorp](https://robertsspaceindustries.com/en/comm-link/spectrum-dispatch/14556-Portfolio-ArcCorp). No game assets were extracted or used.

For the live destination panel, see [the official SDK](https://github.com/cig-oss/starcitizen-sdk/releases), [RSI's travel fields](https://developers.robertsspaceindustries.com/sc/sdk/5.0.0/api/sc-game-telemetry-v1/messages/vehiclequantumtravel/) and the [flight reference](../REFERENCE.md). A named destination, time estimate and remaining distance can be absent. The viewer's camera path does not represent a measured trajectory.

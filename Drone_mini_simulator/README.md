# Drone Mini — Interactive Mobile Ground-Control Simulator

A **working mobile-first UI demonstration** for the Drone Mini project. It is a simulation only. No STM32, LoRa, ESP32, camera receiver, Wi-Fi radio, ESC, or aircraft is connected or controlled.

## Fastest way to open

1. Open `Drone_Mini_Standalone.html` in Chrome on your PC (downloaded separately).
2. Use your browser's mobile simulator extension, or press **F12 → Toggle device toolbar** (`Ctrl+Shift+M` in Chrome) and choose a phone viewport (for example, 390 × 844).
3. Press **Connect simulation** on Home. To test a full flight: **Arm → Confirm → Takeoff → Confirm**.
4. Switch between **Home, Control, Map, Video, Setup** using the bottom navigation.

This ZIP contains the editable source files:

- `index.html` — structure and screens.
- `styles.css` — all responsive mobile styling.
- `app.js` — simulation state, telemetry, controls, map, video demo, and settings.
- `previews/` — screenshots captured in a simulated mobile viewport.

Open `index.html` directly in Chrome (internet not required). Some browser security policies can restrict the image-export button on `file://` pages; if needed, run a local web server. Example: `python -m http.server 8000`, then open `http://localhost:8000`.

## Working interactions

- **Connect / Disconnect:** local simulated ground-station link.
- **Arm / Disarm:** includes confirmation, GPS and battery checks.
- **Takeoff / Hold / Land / RTL / Emergency stop:** animate the test drone status and GPS marker; do not control hardware.
- **Virtual joysticks:** switch on Enable, then touch/drag the sticks; the simulator shows axis values and changes demo telemetry while flying.
- **Map / Mission:** synthetic offline test map, panning, zooming, add or undo waypoints, clear route, begin/pause/resume mission, simulated auto-tracking.
- **Video:** animated synthetic aerial image, video HUD, exposure control, fullscreen, capture a synthetic PNG, and a recording _indicator_ (no video file is saved).
- **Settings:** STM32 hardware display, flight mode, target height, payload toggle, radio profile, video system type, failsafe settings and diagnostic sliders.
- **Test panel:** change GPS satellite count, battery, wind, radio strength, simulate link loss and reset session.

## System design this UI represents

- **Airborne:** STM32H743 (flight management), STM32F103 (I/O controller), GNSS, sensors, LoRa radio, ESCs and separate FPV video transmitter.
- **Ground:** ESP32-S3 with LoRa and Wi-Fi, plus a separate video receiver/encoder compatible with the selected FPV architecture.
- **Phone:** the intended single interface for telemetry, flight planning, monitoring, video and approved commands.

## Important engineering boundary

This is **not flight controller firmware** and **not flight-ready ground control software**. The fictional map does not show real geographic coordinates. The aircraft, signal, live feed, battery, navigation states and safety actions are simulated.

Before real-aircraft integration, build and validate authenticated telemetry and command interfaces, watchdog/arming checks, loss-of-link failsafes, a proven RC intervention path, comprehensive logging, video receiver protocol integration, UI control arbitration, and applicable flight/regulatory requirements. Phone joysticks over low-rate LoRa cannot be assumed to provide safe real-time manual flight control.

## Modifying the app

The application is plain HTML, CSS and JavaScript with **no npm packages, no CDN dependency and no server requirement** for normal simulation use. Edit the three source files in Visual Studio Code and refresh the browser.

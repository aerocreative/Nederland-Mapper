# Nederland Topographic Projection

Touchscreen-controlled projection mapping for a topographic model of the
Nederland, Colorado area, running on a Raspberry Pi 4.

Six topics, each a short story of slides (`controller/exhibit_content.py`): one idea per slide in large text, in English and
Spanish, with its own picture on the model (mapper views 0 to 33), a short map key, and a Sources slide at the end (`SOURCES.md`).
[HOW_IT_WORKS.md](HOW_IT_WORKS.md) is for running the exhibit; [NOTES.md](NOTES.md) has the technical record.

```
 ┌──────────────────────────┐      OSC over UDP       ┌──────────────────────────┐
 │  controller/             │   /layer 0..33 :9000    │  NederlandMapper/        │
 │  nederland_control.py    │ ──────────────────────▶ │  openFrameworks +        │
 │  full screen on the      │                         │  ofxPiMapper             │
 │  DSI touchscreen         │                         │  full screen on projector│
 └──────────────────────────┘                         └──────────────────────────┘
```

* **controller/** – Python/Tkinter app (no extra packages). The home screen has six
  picture bars; tapping one opens that topic's slides, and each slide projects its own
  picture. Home, or 3 minutes without a tap, goes back to the menu and a white model.
  All text is in English and Spanish (Español / English button on every screen).
* **NederlandMapper/** – an openFrameworks app wrapping ofxPiMapper. It adds a
  custom source called **"Nederland Layers"** that shows one of 34 views (pictures,
  slide animations, live weather) and cross-fades between them when told to over OSC.
* **scripts/live_temperature.py** – makes layer 5 (live air temperature from
  Open-Meteo, every 15 min) as `bin/data/layers/5_live_temperature.png`.
  You map one surface onto the model once; every layer then uses the same warp.

| Layer | Button                     | Picture goes in `~/Desktop/Nederland Layer Images/…` |
|------:|----------------------------|-------------------------------------------------|
| 0     | (home / idle)              | optional folder `0 Home Screen`; plain white if empty |
| 1     | Foliage by Elevation       | `1 Foliage by Elevation/`                       |
| 2     | Water & Glaciers           | `2 Water and Glaciers/`                         |
| 3     | Animal Migration           | `3 Animal Migration/`                           |
| 4     | Nederland Infrastructure   | `4 Nederland Infrastructure/`                   |
| 5     | Live Weather               | none: made by `scripts/live_temperature.py` (don't create a `5` folder) |
| 31-33 | (Live Weather slides)      | none: wind, snow and rain, the week ahead, animated by the mapper from `bin/data/weather/` (`scripts/live_weather.py`) |

Any file name (PNG/JPG), the newest picture in a folder wins, and the mapper picks changes up
within seconds without a restart (`STATUS.txt` in that folder reports what is used and what is wrong).
Until real artwork exists each layer shows an animated, colour-coded placeholder, handy for mapping.

**Robustness:** both programs run under `scripts/supervise.sh` (restart on crash/hang, event log in
`logs/events.log`), the saved mapping is snapshotted and self-restoring, OSC is received by a hardened
receiver bound to 127.0.0.1, and ofxPiMapper's typed shortcuts (`new`, `ext`, `rbt`, `sdn`) are blocked.
See `HOW_IT_WORKS.md` (operating the exhibit) and `NOTES.md` (technical notes, history, plan).

---

## Hardware note: projector port

The Pi 4 has no video output on USB. The projector must be on one of the two
**micro-HDMI** ports (use HDMI0, the one nearest the USB-C power port). The DSI
touchscreen uses the ribbon-cable DSI connector. The two show up as separate
outputs (e.g. `HDMI-1` and `DSI-1`) on one extended desktop.

## 1. Prepare Raspberry Pi OS

1. Use **Raspberry Pi OS (64-bit) with Desktop**.
2. Switch the desktop to **X11** (reliable window placement and touch mapping):
   `sudo raspi-config` → *Advanced Options* → *Wayland* → **X11**, then reboot.
3. Confirm both screens are detected:
   ```bash
   DISPLAY=:0 xrandr --listmonitors
   ```
   You should see a `DSI-…` line and an `HDMI-…` line. Arrange them side by
   side in *Screen Configuration* if needed (the controller finds the DSI
   screen automatically wherever it sits).
4. Tkinter is normally preinstalled; if not: `sudo apt install python3-tk`.

## 2. Build NederlandMapper

1. Install openFrameworks for Raspberry Pi following the official openFrameworks
   Linux/Raspberry Pi setup guide (download the release, run the
   `install_dependencies.sh` script, then compile oF).
2. Install the ofxPiMapper addon:
   ```bash
   cd ~/openFrameworks/addons
   git clone https://github.com/kr15h/ofxPiMapper.git
   ```
3. Copy this project's `NederlandMapper` folder to
   `~/openFrameworks/apps/myApps/NederlandMapper`, then:
   ```bash
   cd ~/openFrameworks/apps/myApps/NederlandMapper
   make -j4
   ```
   The first build takes a while. If the build complains about a missing
   addon, check ofxPiMapper's README for its current dependency list and add
   it to `addons.make`.

## 3. Install the controller

Copy this whole folder to `~/nederland-projection` (the user here is `map`; if yours differs,
change the path in `autostart/nederland-projection.desktop`).

Test it on its own:

```bash
~/nederland-projection/scripts/start_controller.sh
```

Options: `--windowed` (test window), `--show-cursor`, `--geometry 800x480+0+0`
(force placement), `--host`/`--port` (if the mapper runs elsewhere). Press
**Esc** with a keyboard attached to quit.

## 4. Map the projection (one-time calibration)

Plug a USB mouse and keyboard into the Pi, then run:

```bash
~/nederland-projection/scripts/start_mapper.sh
```

The mapper finds the projector by output name (`PROJECTOR_OUTPUT`, default `HDMI-1`; see
`DISPLAY=:0 xrandr --listmonitors`), falling back to monitor index `PROJECTOR_MONITOR` (default 1).
If the projector isn't found it opens a window rather than covering the touchscreen.

In the projected window (ofxPiMapper's standard keys; press **i** to show its
on-screen key reference):

* **4** – source selection: choose **Nederland Layers** for the surface.
* **3** – projection mapping: add a quad (or grid-warp) surface and drag its
  corners/points to line up with the model's edges.
* **2** – texture mapping: adjust which part of the image lands on the surface.
* Save the mapping (the save shortcut is listed in the **i** overlay), then
  **1** to return to presentation mode.

The placeholder border and contour rings make alignment easy. Ideally your
real artwork is made from the same DEM/map extent as the physical model, so
once one layer lines up they all do.

## 5. Run everything at boot

```bash
mkdir -p ~/.config/autostart
cp ~/nederland-projection/autostart/nederland-projection.desktop ~/.config/autostart/
```

Reboot. `start_all.sh` waits for the screen layout, starts the mapper on the projector under a
supervisor, then the touch menu (which shows a loading screen until the mapper answers). Logs:
`/tmp/nederland_mapper.log`, `/tmp/nederland_controller.log`, and the persistent `logs/events.log`.
`scripts/status.sh` prints a health report; `scripts/restart_all.sh` / `stop_all.sh` control both programs.

## Editing content

* **Slide text, colours and map keys:** `controller/exhibit_content.py`; its first lines hold the
  writing rules (about 35 words a slide, English and Spanish, every fact in `SOURCES.md`).
* **Check it:** `python3 controller/nederland_control.py --selftest` draws every screen out of
  sight and prints any error, and any text that does not fit.
* **Projected images:** the Desktop folder above (the old `NederlandMapper/bin/data/layers/N_name.png`
  location still works as a fallback). The working size is `layerSource{1280, 720}` in `src/ofApp.h`
  (the projector's size); pictures are shrunk to it, never enlarged. No rebuild or restart for images.
* **Fade time:** `fadeSeconds` in `src/LayerSource.h`, or send OSC `/fade <seconds>`. `/reload` re-reads the pictures.
* **Adding a slide:** add it to its topic in `exhibit_content.py` with a `view` number. A new view also
  needs a numbered picture folder, `layers.resize` and a `set(...)` line in `LayerSource.cpp`.

## Troubleshooting

| Symptom | Fix |
|---|---|
| Buttons respond but projection doesn't change | Check the mapper is running and the surface's source is **Nederland Layers** (mode 4). Look in `/tmp/nederland_mapper.log` for `layer -> N`. |
| Touches land in the wrong place | Run `xinput list`, find the touchscreen's name, then `DISPLAY=:0 xinput map-to-output "<name>" DSI-1`. Add the name to the `grep` in `start_controller.sh` if it isn't matched. |
| Controller appears on the projector | Set `--geometry` explicitly, e.g. `--geometry 720x1280+1920+0` using the DSI values from `xrandr --listmonitors`. |
| Mapper opens on the wrong screen | Set `PROJECTOR_OUTPUT` to the projector's output name (default `HDMI-1`). |
| Screen goes blank after a while | `start_controller.sh` disables blanking; also turn off *Screen Blanking* in `raspi-config` → *Display Options*. |

### Testing on another computer

`python3 controller/nederland_control.py --windowed --show-cursor` runs the UI
anywhere with Python 3. Point `--host` at the Pi's IP to drive the projection
remotely — and start the mapper with `NEDERLAND_OSC_HOST=0.0.0.0` (it listens on 127.0.0.1 only by default).

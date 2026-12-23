# Nederland Topographic Projection: how it works

Practical guide for whoever looks after the exhibit. `NOTES.md` (same folder on the
USB stick) has the full technical notes, history and the running plan.
Last updated 2026-12-10 for **version 5 (V5)**. Version 1 is kept as `NederlandProjection_V1.zip`.

## In one minute

- A Raspberry Pi 4 runs the exhibit. The **touchscreen menu** (7" screen) has five topics. Tapping one starts a short
  story of **slides**: one idea per slide, in large text, with **Back** and **Next** at the bottom.
- **Every slide lights up its own picture on the model**, showing only what that slide talks about (for example: first
  only the glaciers, then where their meltwater goes, then the land that fills Barker Reservoir). Under the text is a
  small key for the colours on that slide.
- The last slide of each topic is **Sources**: short citations (what the information is and who published it) and a few official websites for reading more. The exact pages are in `SOURCES.md`, not on the screen. **⌂ Home** (top left) returns to the menu and the model goes plain white.
- **Live Temperature** projects the current air temperature, made from NOAA weather models every 15 minutes
  (needs Wi-Fi). The picture has no numbers on it; the readings are on the touchscreen.
- **Español / English** is in the top right corner of every screen, away from the other buttons.
- A screen nobody touches for 3 minutes goes back to the menu, in English (`IDLE_RESET_S` in the controller; 0 = never).
- Everything starts by itself when the Pi powers on, and a small watchdog restarts any part that crashes or freezes.
- The pictures live in the folder **"Nederland Layer Images" on the Desktop** (the live map is made automatically).
  All of them are drawn to the exact area the model covers; `nederland-projection/MAP_SPEC.md` says how.

## Staff guide on the touchscreen (since 2026-11-12)

Every time someone starts the exhibit, the touchscreen shows a **staff guide** after "Starting the projector": four parts
(opening and closing; lining up the projection; when something is wrong; first-time setup), 16 short pages with
Back / Next. Pages that need a picture have a drawing beside the text, and keys are colour-coded: green to press or tap,
red never to press, amber words to check or wait for. **Start the exhibit** (top right, on every page) opens the visitor menu.
If nobody touches the guide for 2 minutes the exhibit starts by itself, so an unattended power-on still ends on the menu.
After an update or a crash the exhibit restarts on its own and opens on the menu, because a visitor may be standing there.
To open it again: hold a finger on the title "Nederland, Colorado" for 3 seconds, or tap **? Staff guide** in the bottom
strip (mouse + keyboard plugged in). The text is in `controller/staff_guide.py`, the drawings in `controller/guide_diagrams.py`; the settings `GUIDE_AT_LAUNCH`
(False = don't show it at start) and `GUIDE_TIMEOUT_S` are at the top of `controller/nederland_control.py`.
The model stays plain white while the guide is open.

## Changing the words

All visitor text is in **`controller/exhibit_content.py`**: for each topic its slides (`view` = which picture to project,
`head`, `text` in English and Spanish, `key` = the colours shown under the text) and its `sources`. The rules are at the
top of that file: about 35 words per slide, plain statements, every fact from a listed source. The web addresses of the
sources are in **`SOURCES.md`**. Restart after editing (Restart icon). If a slide is too long its text is shrunk, and
below 20 px the controller log says `slide text does not fit`.

## Adding or changing the pictures

Open **Desktop → Nederland Layer Images**. Put one picture in each numbered folder:

| Folder | Shown on |
|---|---|
| `1 Foliage by Elevation` | Foliage: first slide and "All the colors" |
| `21`, `22`, `23 Foliage - ...` | Foliage: around town / high forest / above the trees (the same picture with one zone lit) |
| `11`, `12`, `13 Water - ...` | Water: glaciers only / meltwater paths / land that fills Barker Reservoir |
| `2 Water and Glaciers` | Water: last slide (everything together) |
| `14`, `15`, `16 Elk - ...` | Animals: elk in summer / in winter / routes and road crossings |
| `7 Wildlife - Moose`, `8 ... Mule Deer`, `9 ... Black Bear` | Animals: moose, mule deer, black bear slides |
| `17`, `18`, `19`, `20 Infrastructure - ...` | Infrastructure: roads / homes and fire stations / water and power / railroad |
| `3`, `4`, `6`, `10` | Full pictures kept from V1. No slide uses them now, but 6 and 4 are what the slide pictures are made from |

**Where the slide pictures (11 to 23) come from.** They are made on the Pi from the full pictures:
`python3 scripts/make_story_pictures.py` (water 11-13 from folder 2, elk 14-16 from folder 6, foliage 21-23 from folder 1)
and `python3 scripts/make_infrastructure_map.py --all` (4 and 17-20 from OpenStreetMap data). **If you replace a full
picture, run the script again** or the slides will show the old one. You can also drop your own picture into any numbered folder.

- File names don't matter; PNG or JPG. Best size **1280 × 720** (the projector's size). Bigger pictures
  are shrunk automatically, smaller ones stretched. The picture is stretched to fill the whole area you
  lined up on the model (its four corners go to the four corners of the mapped area).
- The projector notices new pictures **within a few seconds**, with no restart. To replace one, drop the new
  picture in the same folder: the **newest** picture in a folder is used.
- Open **`STATUS.txt`** in that folder to see which picture each view is using and whether anything is wrong
  (damaged file, unsupported type, still copying…). A bad new file never replaces a good picture.
- `0 Home Screen` (since 2026-12-02): white, with contour lines every 500 ft (labelled), Eldora's ski runs, the
  Continental Divide and named landmarks, made by
  `scripts/make_ski_landmarks.py`. These names are the only words in a picture, allowed on the home screen only.
  Delete the folder's picture to get plain white back.
- `28`, `29`, `30 Mountains - ...`: the Mountains topic (peaks, Eldora ski area, Continental Divide), also from `make_ski_landmarks.py`.
- Until a view has a picture it shows an animated test pattern (handy for lining things up).
- Don't make a `5 …` folder: view 5 is the live temperature map, and a picture there would replace it.
- **"You are here" (since 2026-11-11).** A red dot is drawn by the projector on every picture; the words "You are here / Usted está aquí" appear beside it only on the white home screen and fade away inside a topic. Both are drawn by the projector
  program, never baked into a picture. It marks Wild Bear Nature Center (pixel 944, 417 of the
  1280 × 720 picture). To move or hide it, add `export NEDERLAND_YOU_ARE_HERE="x,y"` (or `="off"`) to `scripts/start_mapper.sh`.
- **Infrastructure picture (since 2026-11-11).** `4 Nederland Infrastructure/4_infrastructure.png` is drawn from OpenStreetMap
  data by `scripts/make_infrastructure_map.py` (roads, railroad, power lines, dams and reservoirs, ski lifts, buildings, fire
  stations, schools). Run it again with `--fetch` to redraw from fresh map data. You can replace the picture with your own.
- **Map keys.** Each slide shows its own short key under the text; the full foliage key is the slide "All the colors".
  They are the `key` lists in `controller/exhibit_content.py` (V1's `legends.json` is gone).
- **Water & Glaciers picture (2026-11-11).** `2 Water and Glaciers/2_water.png` shows the streams traced from the model's own elevation
  data, the land that drains into Barker Reservoir (bright), the lakes, and the five named glaciers with the path their meltwater takes.
- **Animals.** The Animal Migration topic is now a row of slides (elk in summer, elk in winter, crossing the road, moose,
  mule deer, black bears); V1's animal buttons are gone. The all-animals picture (3) and bighorn (10) are not shown.

## Slide animations

When a visitor taps Next, the slide's picture builds itself up and ends on the still. The mapper draws each frame on the
graphics chip from a few small data pictures in `~/nederland-projection/animations/<view>_<name>/` (`anim0.png` and up,
`anim.txt`), which say when each spot of the picture lights up, flashes or pulses. Nothing is played as a video. The
picture gets 30 new frames a second, as the old videos did, which leaves the Pi's graphics chip room to spare; the program
itself keeps running at 60, so the touchscreen and corner dragging stay quick. If those files are missing or do not work, it plays the `loop.mp4` in the same folder instead.
To change an animation, edit and rerun `animations/make_slide_animations.py` in the repo; it writes both.

## Slide sounds (V4)

When a visitor taps Next onto a slide, its sound plays with its animation: birds, a creek, wind, an elk
bugle or a quiet town. Each clip is 7 to 10 seconds long, made as a seamless loop (its
last second is laid over its first), and repeats with no gap for as long as the slide stays up. The mapper
loads all of them once at start, so changing slides never waits for a file. Leaving the slide fades it out
within a second. Each topic's Sources slide names the recordists whose licences require credit (`audio/CREDITS.md` has the full list). The live temperature slides are silent.

- The sounds are `~/nederland-projection/audio/<view>_<name>.ogg`. The updater copies them from `audio/`
  in the repo. A view with no file is silent. To change one, rebuild it with `audio/make_slide_sounds.py`
  (sources and licences in `audio/CREDITS.md`).
- The "Sound on" / "Sound off" button sits next to the language button on every slide. It goes back to
  on when the exhibit resets itself.
- Sound plays from the projector's speaker (HDMI). `start_all.sh` picks that output every time the exhibit
  starts. Set the volume with the speaker icon on the taskbar.

## Live temperature (button 5)

- `scripts/live_temperature.py` asks Open-Meteo (NOAA GFS and HRRR weather models; no API key) for the temperature at 64 points over the
  area the model covers, blends them into a smooth gradient, and saves the map as
  `~/openFrameworks/apps/myApps/NederlandMapper/bin/data/layers/5_live_temperature.png` every 15 minutes. The projector
  picks it up by itself. Colours: purple 0°F → blue 32°F → yellow 66°F → red 100°F, one band per degree (no numbers or dots on the model).
  The blend makes the warmest and coldest spots look a few degrees milder than the readings; `RADIUS` in the script sets how much.
- The touchscreen's first Live Temperature slide shows the range ("Latest readings (4:38 PM): 33°F to 51°F.").
- **No internet?** The last map stays on the projector and the page says "No new readings since …". It retries every minute.
- The map covers the same area as the model (since 2026-11-11; before that it was a 10-mile square, which was too small).
  To change it, edit `MODEL_W/E/S/N` at the top of `scripts/open_meteo.py`.
- Its log: `/tmp/nederland_livetemp.log`; `scripts/status.sh` shows how old the map is.
- **Wind, snow and rain, the week ahead (since 2026-12-09):** the next three Live Weather slides move. The same program
  also fetches the 7-day forecast once an hour and leaves small data pictures in `bin/data/weather/`; the mapper animates
  them on the graphics chip: streaks flowing with the wind, white sparkles (snow) and blue dots (rain) where the forecast has snow or rain this
  hour, and the week played from now, 10 seconds a day, dimmed at night. Like the slide animations they get 30 new frames
  a second. Until the first data arrive those slides show a test pattern. `--demo` makes up a week for testing without internet.
- **The week on the touchscreen (since 2026-12-10):** a box for each day in Nederland, high on top and low below, in the
  same colours as the map, with the day's snow or rain underneath. Days that have passed drop off.

## Daily use

- Power on and wait ~30–40 s: the touchscreen shows "Starting the projector…", then the staff guide; tap **Start the exhibit** (or wait 2 minutes).
- **✕ Exit** (bottom left of the menu, only with mouse and keyboard plugged in; or Esc) closes **everything**: the menu, the projector program and the live-temperature
  updater; the projector then shows the desktop.
- Desktop icons: **Nederland Projection** = start everything again (only what isn't running);
  **Restart Nederland Projection** = stop and start everything.
- A mouse alone shows the cursor; mouse + keyboard also enable the Exit button, the Esc key and the
  **Staff guide** button. Without them the touchscreen is visitor-proof.
- The menu is one picture bar per topic (since 2026-12-02 the only menu style; Tiles and Circles were removed). The photos
  come from `button-pictures/` in the repo (Desktop folder "Nederland Button Pictures"), named by topic number.

## Lining the projection up with the model (calibration)

Plug in mouse + keyboard, click the projector window, then (ofxPiMapper keys; **i** shows its help):
`4` = choose the source ("Nederland Layers"), `3` = move, resize and drag the corners onto the model, `1` = back to normal.
The staff guide (part 2) walks through it with drawings.

- **Saved by itself (since 2026-12-04):** one second after every change, and at once when `1` is pressed. It stays after
  a restart or a power cut. `s` still works but is not needed.
- In mode 3: drag inside the quad to move it, drag the small square at the end of the line from its middle to resize it
  (or `+` / `-` in 20 % steps), drag a corner dot to reshape it.

- Every save is snapshotted automatically (`bin/data/mapping_backups/`, newest 40 kept). If the mapping is ever
  wiped, damaged or missing, the next start restores the newest good snapshot by itself.
- To put back an **older** mapping by hand: `scripts/stop_all.sh`, then copy the snapshot you want (named by date and time)
  over the live file: `cp ~/openFrameworks/apps/myApps/NederlandMapper/bin/data/mapping_backups/ofxpimapper_<date>_<time>.xml
  ~/openFrameworks/apps/myApps/NederlandMapper/bin/data/ofxpimapper.xml`, then start with the Nederland Projection icon.
- Keys that change the
  mapping in mode 3: Backspace/Delete (removes the selected surface), q t g h c (add surfaces), Shift+F (quad to full
  screen), f (next preset); z undoes. Arrow keys nudge the selected corner 1 px (10 px with Shift).
- The typed words `new`, `ext`, `rbt`, `sdn` (ofxPiMapper shortcuts that delete all surfaces / quit / reboot) are
  **disabled**, because typing e.g. "renew" in the projector window used to wipe the mapping. To delete one surface,
  select it in mode 3 and press Backspace/Delete.
- Esc no longer closes the projector program.

## When something looks wrong

Run `~/nederland-projection/scripts/status.sh` in a terminal. It shows both programs, how long ago the projector
program last reported in, temperature/throttling, the picture status and the last events.

| Symptom | What to do |
|---|---|
| Projector black | Wait 20 s (it may be restarting). `status.sh`; then the **Restart** icon. Check the mapping isn't empty: it self-restores, see `logs/events.log` and `/tmp/nederland_mapper.log`. |
| Touchscreen says "Projector restarting…" | The projector program stopped and is being restarted automatically; the menu returns by itself in ~15 s. |
| Picture doesn't change after adding it | Open `STATUS.txt` in the images folder. Put the picture *inside* a numbered folder (a loose picture in the main folder is ignored unless its name starts with the view number). |
| Buttons do nothing / wrong layer | `status.sh` → "OSC port 9000 listening"? Restart icon. |
| Mapper opens on the touchscreen | Output names changed: `DISPLAY=:0 xrandr --listmonitors`; start with `PROJECTOR_OUTPUT=<name>` (default `HDMI-1`). If the projector is missing it opens a *window* instead. |
| Projector not detected | Use micro-HDMI port **HDMI0** (next to USB-C power); keep `video=HDMI-A-1:1280x720@60D` at the end of `/boot/firmware/cmdline.txt`. |
| Taskbar on the projector / touchscreen blank | `DSI-1` must be the primary display. |
| Pi very hot | There is no fan; 66–70 °C under load. Add a heatsink/fan; check `vcgencmd get_throttled` (0x0 is good). |

Useful: `scripts/restart_all.sh`, `scripts/stop_all.sh`, `scripts/backup_to_usb.sh`; logs in `/tmp/nederland_*.log`
(this boot) and `~/nederland-projection/logs/events.log` (history).
Test a layer without the touchscreen:
`python3 -c "import socket,struct; socket.socket(2,2).sendto(b'/layer\0\0,i\0\0'+struct.pack('>i',1),('127.0.0.1',9000))"`

## What starts at boot

`screen-layout.desktop` arranges the displays (touchscreen left and primary, projector right at +800+0) → `nederland-projection.desktop`
runs `scripts/start_all.sh`, which waits for that layout, then starts three **supervisors** (`scripts/supervise.sh`): one for the projector
program (`NederlandMapper`, restarted on crash, on freeze, and even on a clean exit), one for the touchscreen menu (restarted on crash;
the Exit button / Esc is a deliberate stop: it is not restarted and it **stops the whole projection** via `stop_all.sh`) and one for the
live-temperature updater. Running `start_all.sh` again changes nothing that already runs.

## System tuning (one-time, needs the admin password)

`system/apply_system_tuning.sh` (run by the user: `sudo bash ~/nederland-projection/system/apply_system_tuning.sh`; preview with `--dry-run`;
undo with `--revert`): installs pending updates and firmware, shortens boot (no waiting for the network, no cloud-init), switches off unused
background services and automatic update timers, turns Wi-Fi power-saving off, and enables the **hardware watchdog** so the Pi reboots itself if
the operating system freezes. Reboot afterwards. Status: see NOTES.md → System tuning.

## Backups

**Versions.** `nederland-projection/VERSION` says which version is installed (`status.sh` prints it). Release zips:
`NederlandProjection_V1.zip` and `NederlandProjection_V2.zip` on the stick and in `~/Nederland-Projection-V1/` and
`~/Nederland-Projection-V2/` on the Pi. To go back to V1, restore from its zip as described below. From V3 on, each version
is a merge on GitHub with marker branches (`v5` is the merge that brought V5 in); `releases/README_V5.txt` says how to go back.

`scripts/backup_to_usb.sh` writes `NederlandProjection_<date>_<time>.zip` (project, built mapper with its saved mapping and snapshots, **the pictures**,
system config, addon patches) plus fresh copies of `NOTES.md`, this file, `SOURCES.md`, `MAP_SPEC.md` and `FOR_CLOUD_SESSION.md` (what changed, written for the chat session that stores the project files) to every USB stick mounted under `/media/map/`.

### Restore / rebuild from scratch on a new Pi

1. Raspberry Pi OS 64-bit (desktop), user `map`, auto-login on. `raspi-config` → Advanced → Wayland → **X11**; `sudo raspi-config nonint do_blanking 1`.
2. Append ` video=HDMI-A-1:1280x720@60D` to the single line in `/boot/firmware/cmdline.txt`.
3. openFrameworks 0.12.1 linuxaarch64 into `~/openFrameworks`. Remove `libgconf-2-4` from `scripts/linux/debian/install_dependencies.sh`, run it,
   then `scripts/linux/compileOF.sh -j4`.
4. `git clone https://github.com/kr15h/ofxPiMapper ~/openFrameworks/addons/ofxPiMapper`, then `git apply addon-patches/ofxPiMapper.diff`
   (or copy the patched `Vec2.cpp`/`Vec3.cpp` into `src/Types/`). Do **not** use ofxOMXPlayer / `addons.make.rpi`.
5. Unzip; copy `nederland-projection/` to `~/` and `mapper-as-built/NederlandMapper` to `~/openFrameworks/apps/myApps/`
   (it contains the saved mapping, snapshots and the binary; to rebuild: `make JOBS=-j3` there; the first build takes a long time).
   Copy `layer-images/Nederland Layer Images` to `~/Desktop/`.
6. Copy `system-config/autostart/*` to `~/.config/autostart/`, `system-config/desktop/*` to `~/Desktop/`, `system-config/libfm/libfm.conf` to `~/.config/libfm/`.
7. Run the system tuning script, reboot. Expect `DISPLAY=:0 xrandr --listmonitors` to show DSI-1 primary at +0+0 and HDMI-1 1280×720 at +800+0.

## Changes come from GitHub (since 2026-11-30)

Everything is kept in the private GitHub repo `aerocreative/Nederland-Mapper`. Make changes there (merge them into `main`). The Pi
checks every time the exhibit starts (10 seconds at most) and every 5 minutes, and installs what is new. A change to the
projector program takes about 3 minutes to build, so that one starts with the old version and switches over afterwards. If the exhibit is running it restarts by itself, but only while it shows the home screen.
Update now: `~/nederland-projection/scripts/update_from_github.sh`. What happened: `grep -a update: ~/nederland-projection/logs/events.log`.
A change that does not build, or that breaks any touchscreen screen, is not installed; the exhibit keeps the version it has. Replaced files are kept in `~/backups/github-update/`.

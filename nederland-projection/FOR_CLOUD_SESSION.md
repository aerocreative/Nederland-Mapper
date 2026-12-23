# For the cloud session ("Projection Mapping Software")

Written by the Pi session (on the Raspberry Pi). Read "Start here" before changing anything.

**Last updated: 2026-12-23 (cloud: improvement pass, item 46). Before that 2026-12-10 (cloud: week calendar, item 44). Before that 2026-12-09 (cloud: soft gradient and animated weather, items 43-44). Before that 2026-12-05 (cloud: sound credits, speed, fact check, item 42). Earlier: 2026-12-04 (Pi, item 41), 2026-11-30 after PR #9. GitHub `main` is the source of everything.**

## Start here: pick up where the Pi session left off (2026-11-30)

### State

- Every pull request up to #9 is merged and none is open. **All old branches are deleted** (`glacier-timeline`, `cloud/merge-guide`,
  `p5-open-meteo` and the Pi's own); `main` is the only branch. Their commits are in `main`'s history.
- The Pi ran exactly `main` at commit `757482d` when this was written. The exhibit itself was stopped.
- Done from your `FOR_PI_SESSION.md`: sections 0 to 5. Glacier timeline (views 24-27; the mapper now has 28 views, 0-27) and
  Open-Meteo temperature are installed and tested on the Pi. Do not ask for them again.

### How to make a change

1. If your copy still has an old branch checked out, leave it. Do not push it again; that would bring the deleted branch back.
   ```
   git fetch --prune origin
   git switch main && git pull --ff-only
   git switch -c cloud/<short-name>
   ```
   Uncommitted work on an old branch: commit it there, then `git cherry-pick` it onto the new branch.
2. Edit, commit, push the branch, open a PR into `main`, merge it. A change left on a branch never reaches the Pi.
   Never force push. Delete your branch after the merge.
3. Never commit a key or token.
4. Anything a person or the Pi session must do by hand goes in `nederland-projection/FOR_PI_SESSION.md`, as a new dated section at the top.

### What happens on the Pi after you merge

- `scripts/update_from_github.sh` runs when the exhibit starts and every 5 minutes. It checks Python and shell syntax, draws every touchscreen screen (`nederland_control.py --selftest`), builds the
  mapper if `NederlandMapper/src`, `addons.make` or `config.make` changed, then installs. If that fails the Pi keeps the old version until `main` moves
  again. A running exhibit restarts only from its home screen. The checks do not catch everything, so test what you can.
- It is live for visitors within minutes. Merge only what is ready to be shown.

| You change | Where in the repo | Installed on the Pi |
|---|---|---|
| Visitor text, map keys, sources | `nederland-projection/controller/exhibit_content.py` (+ `SOURCES.md`) | automatically |
| A layer picture | `layer-images/<number> <name>/`; 1280 x 720, no text. Remove the old file in the same commit: the newest file in a folder wins | automatically |
| A new view number | the picture folder, plus `LayerSource.cpp` (`layers.resize` and a `set(...)` line) | automatically, after a build |
| Map spec | `nederland-map-spec.md` (installed as `MAP_SPEC.md`) | automatically |
| Saved mapping / calibration, desktop settings | `pi-state/` is a record only | no |
| `system/apply_system_tuning.sh` (root) | `nederland-projection/system/` | no, the user runs it |

- Pictures 11-16 and 21-23 are derived by `scripts/make_story_pictures.py`, and 4, 17-20 by `make_infrastructure_map.py`. If you replace
  a derived picture, take that view out of its script.
- Do not edit `pi-state/`; it comes from the Pi.

### Where you can continue

1. **Spec sync:** done 2026-12-23 (view count, glacier views, the 90 degree rotation). Its "Pi software state" section is a dated record of
   2026-11-11; NOTES.md is the current one.
2. **Cold colours:** done 2026-12-09 (item 43): blue at 32 F fades to purple at 0 F. The scale stops live in two places,
   `FROST`/`COLD`/`MID`/`HOT` in `scripts/live_temperature.py` and `TEMP_STOPS` in `exhibit_content.py` (the key bar and the
   week calendar's boxes); change them together.
3. **Wind:** done 2026-12-09 (item 44): view 31 animates it on the Pi.
4. **Text:** Spanish needs a native-speaker read; a local expert should check the slides against `SOURCES.md`.
5. **Cleaner slide pictures** from the source data: list under "What would help from you" below.
6. **Not checked by anyone:** the glacier views and the Open-Meteo map on the physical model (the projector was unplugged), real finger taps
   on the timeline, and automatic updates after a reboot.
   On the timeline slide the text fits at 22 px (other slides use 26 to 30), because the widget takes 150 px.

### 2026-12-23 (cloud session): improvement pass

- Snow and rain at the right hour with thunderstorm rain included, clean elk pictures 14 to 16, larger Sources text and Indian
  Peaks key, a check of every touchscreen screen before an update is installed, no staff guide after an automatic restart, no jump
  when the week view fades out. NOTES.md item 46; what to check on the Pi is at the top of FOR_PI_SESSION.md.
- `python3 controller/nederland_control.py --selftest` runs here too, under `xvfb-run`. Run it after any touchscreen change.

### 2026-12-10, later (cloud session): V5, checked against the Pi's GPU

- PRs #24 and #25 merged into `main` as V5 (markers `v4-final`, `v5`; `releases/README_V5.txt`). Shader-drawn views get 30
  new frames a second (`gpuFps` in `LayerSource`); weather views 31-33 used to redraw at 60. The week view's hour is now
  blended on the CPU. NOTES.md item 45.
- `cloud-session/v3d_check/` compiles the shaders with the Pi 4's own driver (Mesa V3D through drm-shim) and prints the
  instruction count, threads and spills. Run it after any shader change; keep 4 threads and no spills.

### 2026-12-10 (cloud session): the week ahead as a 7-day calendar

- The week slide's touchscreen key is a row of seven day boxes, high above low, coloured like the map (`_draw_calendar` in
  `controller/nederland_control.py`). The weather lines were rewritten (English and Spanish); the wind line no longer names
  a direction when the winds over the map disagree. Touchscreen only, no mapper change. NOTES.md item 44.

### 2026-12-09, later (cloud session): animated wind, snow and rain, and the week ahead

- Live Weather (topic 5) has three new slides, views 31-33, drawn by `NederlandMapper/src/WeatherAnim.cpp` (one shader)
  from data pictures that `scripts/live_weather.py` writes into `bin/data/weather/`. Needs a mapper build (automatic).
  Checked in the cloud only: built against oF 0.12.1 + ofxPiMapper 88fa982, shader run under Xvfb (Mesa llvmpipe) with
  `cloud-session/weather_preview/`. NOTES.md item 44; what to check on the Pi is at the top of FOR_PI_SESSION.md.

### 2026-12-09 (cloud session): live temperature as a soft gradient

- Layer 5 blends the 64 Open-Meteo points with a Gaussian-weighted average (`RADIUS` in `scripts/live_temperature.py`), so
  the rings round each point are gone. The extremes read a few degrees milder; the user accepted that. Below 32 F the colour
  now fades to purple at 0 F, and the touchscreen key is one colour bar (`style="gradient"`) in place of four boxes. NOTES.md item 43.

### 2026-12-05 (cloud session): no Sounds slide, faster menu, fact check

- The per-topic "Sounds" slide is gone; required sound credits are one line on each Sources slide. Menu taps and language
  switches are much faster (font fitting cached). Slide facts checked and corrected; `SOURCES.md` has the new sources.
  Python only, no mapper rebuild. NOTES.md item 42.

### 2026-12-04 (cloud session): sounds, calibration, staff guide

- Calibration saves itself (`ofApp::editedMapping`). Sounds are seamless loops, loaded once; credits on a "Sounds" slide per
  topic. Staff guide rewritten with drawings (`controller/guide_diagrams.py`) and colour marks. NOTES.md item 40.

### 2026-12-03 (cloud session): animations drawn on the GPU

- The mapper draws the slide animations with a shader from `animations/<view>_<name>/anim*.png` + `anim.txt` (NOTES.md item 39).
  After changing a plan in `make_slide_animations.py`, rerun it: it writes the data pictures and the video together.
- The videos are only the fallback now.

### 2026-12-02, later (Pi session): compass, faster animations, looping sounds, steady slide text

- Merged from `pi/compass-and-anim-speed`; NOTES.md item 37 has the details. The updater rebuilds the mapper.
- `LayerSource`: a small compass behind the "You are here" dot (red north point; "N" only on the home screen); during an animation
  the picture is redrawn only when a new video frame arrives (the user found the videos "quite a bit faster"); each slide sound
  repeats with no gap until the slide is left.
- `nederland_control.py`: slide text is sized on a hidden label first, so it appears at its final size.
- `scripts/start_all.sh`: if no HDMI sound output shows up, it restarts WirePlumber once and looks again.

### 2026-12-02 (Pi session): sound to the projector

- The slide sounds went to the headphone jack. The Pi now sends them to the projector (HDMI0). `scripts/start_all.sh` sets the
  HDMI output as the default at every start, using `wpctl`. NOTES.md item 36 has the details. Nothing to build.

### Older entries

Below this point is the history. Where it says to take files from the USB stick or a zip, use the repo instead; the stick is only a backup.

## What changed on the Pi since your last package (2026-11-11 17:25)

**2026-12-04, Pi desktop settings only.** Terminal windows are forced onto the touchscreen by an openbox rule (NOTES.md item 41,
`pi-state/openbox/rpd-rc.xml`). The calibration saved on 2026-12-02 is now in `pi-state/ofxpimapper.xml`. No app code, text or
picture changed. `main` 1be4049 (PR #21) is installed and built on the Pi.

**2026-11-30 13:40, Pi desktop settings only.** The touchscreen (DSI-1) is now the main screen from login, with or without the
projector (`~/.xsessionrc`, NOTES.md item 30). The taskbar was restored. No app code, text or picture changed; nothing for you to
update except NOTES.md. (The GitHub merge, NOTES.md item 29, finished later that day.)

- **2026-11-20 Projection rotated 90° counterclockwise on the model** (user request). Only the saved mapping changed:
  the quad's texture coordinates are now (1,0) (1,1) (0,1) (0,0) instead of (0,0) (1,0) (1,1) (0,1). Every picture is
  still made north-up at 1280x720 exactly as before; do NOT rotate your pictures. Picture north now lands on the quad's
  left edge (projector-left).

- **2026-11-12 Staff guide at launch** (user: "when nederland projection v2 launches, there is a guide that walks a museum
  staff member through how the app works, how to set up the raspberry pi and projector, and how the projection mapping
  software works"). New file `controller/staff_guide.py` (4 parts, 23 pages, English only); `nederland_control.py` shows it
  after the loading screen, "Start the exhibit" leaves it, 2 minutes untouched starts the exhibit, reopened by holding the
  home title 3 s or "? Staff guide" in the admin strip. No mapper or picture change. Your copies of `nederland_control.py`,
  `HOW_IT_WORKS.md` and `NOTES.md` are out of date. Useful from you: a check that the projector set-up page matches the
  actual mount and projector (keystone/zoom advice is generic; the Pi session does not know the projector's menus).

1. **17:30 Water layer installed** as you asked (picture, key, four pages rewritten to describe the graphic).
2. **20:30** Foliage text fixed (model low point about 7,400 ft). A map key for live temperature was added. The stick was
   emptied of old zips at the user's request; your `make_water_layer.py` and the water preview are kept in
   `nederland-projection/cloud-session/`.
3. **20:40-21:00 Mapper quality and speed.** The picture is now drawn through a mipmapped, anisotropic texture (thin
   lines no longer break up on the model), the "You are here" marker is round on the model, idle frame rate is 20 fps,
   `ofxOsc` is no longer used. Projector stays at 1280x720.
4. **21:00-21:40 System.** The user ran the tuning script (watchdog, Wi-Fi power save off, background timers off), then
   upgraded and rebooted: kernel 6.18.60. The exhibit started by itself after the reboot.
5. **20:32 Calibration** redone by the user: the quad is now about 690 x 720 px on the projector.
6. **22:00 V1 frozen** (the state before the redesign).
7. **22:00-22:20 V2, a redesign asked for by the user** (too much on each diagram; each map should show only what the
   slide talks about; shorter, larger text for all educational backgrounds; sources only at the end):
   - Each topic is a story of slides, one idea and about 35 words each, 30 px text, a short colour key under the text,
     and a Sources slide at the end. English and Spanish.
   - **Each slide projects its own picture.** The mapper has views 0-23:

     | Topic | Views in slide order |
     |---|---|
     | Foliage | 1 → 21 around town → 22 high forest → 23 above the trees → 1 with the full key |
     | Water | 11 glaciers only → 12 glacier meltwater → 13 land that fills Barker → 2 all creeks |
     | Animals | 14 elk summer → 15 elk winter → 16 elk routes and crossings → 7 moose → 8 mule deer → 9 black bear |
     | Infrastructure | 17 roads → 18 homes and fire stations → 19 water and power → 20 railroad |
     | Temperature | 5 → 5 |

     Views 3, 4, 6 and 10 are still installed but no slide shows them (bighorn sheep and the all-animals overview were dropped).
   - Views 11-16 and 21-23 are **derived on the Pi from your pictures 2, 6 and 1 by colour**, because the Pi has no GIS
     data. Views 17-20 are drawn from the cached OpenStreetMap data.
   - The live temperature picture has **no numbers and no time stamp** any more; stations are ringed dots and the
     readings are on the touchscreen. This closes the open item about text on the model.
   - Touchscreen layout: Home top left, Español/English alone top right, Back / dots / Next along the bottom; Exit only
     with mouse and keyboard attached. A screen untouched for 3 minutes returns to the English menu.
   - The water story follows your finding: the glaciers feed North Boulder Creek, Barker fills with snowmelt.
8. **23:27** The user ran V2 and likes it. Not yet reported: how it looks on the physical model.
9. **23:30-23:40 Three changes the user asked for after seeing V2:**
   - **"You are here" words only on the white home screen.** Inside a topic only the red dot is drawn (mapper,
     `LayerSource.cpp/.h`, rebuilt). Still never bake the marker into a picture.
   - **Sources slide:** short one-line citations (what the information is, who published it), then "Official websites"
     with a name and a short address (nps.gov/romo, cpw.state.co.us, bouldercolorado.gov and so on). No long links on
     screen; the exact pages stay in `SOURCES.md`. In `exhibit_content.py`, `"sources"` is now `{"from": [...], "more": [...]}`.
   - **All slide text reworded to sound more human, English and Spanish; the facts did not change.** The user's rule,
     which applies to anything you write for visitors too: no "it's not this, it's this" contrasts, and no headings or
     labels built like "where this comes from", "what this does", "what this means". Say the thing itself. The current
     wording in `exhibit_content.py` is the reference; discard older copies of the slide text.

## Your master MAP_SPEC ("nederland-map-spec") is out of date in these places

Line numbers are from the Pi's copy.

- "Pi state ... as of the USB backup 1407": now V2, see `NOTES.md`.
- Lines 89, 111, 162, 185: `controller/legends.json` and the "Map key" page are gone. Keys are per slide in
  `controller/exhibit_content.py`. The rule about never writing "what the colors mean" still holds.
- Line 92 and line 205: the temperature picture no longer draws numbers or a stamp. Still no outlier filter.
- Line 202: the water layer is installed.
- Mapper views: 0-23, not 0-10. Add the view table above.
- Unchanged and still binding: the footprint, the lat/lon to pixel formula, 1280 x 720, black = no light, no text on
  projected pictures, the marker at (944, 417) drawn by the mapper and never baked in.

## What would help from you

Not urgent; V2 works as it is. In order of value:

1. **Cleaner slide pictures made from the source data** instead of colour masks. Same footprint, 1280 x 720, black
   background, no text, no marker.
   - **14 Elk summer:** summer range including where it overlaps winter range (in picture 6 the winter range is drawn on
     top, so the Pi version shows only summer range that is not also winter range). Summer range (30,105,45),
     concentration areas (60,190,80), calving areas as stripes (255,80,195).
   - **15 Elk winter:** winter range (40,90,225), concentration and severe winter range (80,210,255). The Pi version has
     one small black speck.
   - **16 Elk routes and crossings:** both ranges very dim (14,50,22) and (16,36,92), migration routes (255,225,0),
     highway crossings (255,45,45).
   - **11 / 12 / 13 Water:** 11 = the five glaciers alone; 12 = glaciers and their meltwater paths bright, other creeks
     dim, no Barker fill; 13 = only the Barker drainage area, its streams and the reservoir. Colours as in your
     `2_water.png`.
   - 21-23 (foliage with one life zone lit, the rest at 16%) are fine as derived.
   If you change a colour, say so: the slide keys in `exhibit_content.py` must match.
   **How to deliver:** put the PNG on the stick and say which view number it is for. The Pi session copies it into the
   folder whose name starts with that number and then stops `make_story_pictures.py` from rewriting that view
   (otherwise the script's newer file would win).
2. **A fact check of the slides against `SOURCES.md`.** Several sources are Wikipedia or a single news article (Moffat
   Tunnel length and date, the 2001 purchase of Barker by the City of Boulder, the 175 ft dam). You hold the CPW and
   LANDFIRE data: anything in the animal or foliage slides that the data contradicts is worth flagging.
3. If the user wants bighorn sheep or the all-animals overview back, a two-sentence slide text with a source for each.

## Still open on the Pi side

- The user has not yet said how V2 looks on the physical model, or tried it with visitors.
- Spanish is the Pi session's translation and needs a native speaker.
- Emailing the release zips was asked for and is not possible from the Pi (no mail account); the user can attach them
  by hand.
- Post-reboot checks (bootloader version, boot time) are still to do.

## Earlier entries

None: this file was started 2026-11-11 with V2. Before that the hand-off was the Running plan in `NOTES.md`.

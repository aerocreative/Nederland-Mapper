# 2026-12-23 (cloud session): improvement pass (NOTES.md item 46)

The updater builds the mapper (changed `WeatherAnim` and `LayerSource`). Then, with the user:

1. `/tmp/nederland_livetemp.log` has no `weather views not updated` lines an hour after the update. The forecast request now also asks
   for `showers`, and the cloud could not try it against the real service. If the line is there, copy it into NOTES.md.
2. The first update after this one: `/tmp/nederland_selftest.log` ends with `controller ok: every screen drawn`. If it says
   `skipped`, the updater has no display; note it. Nothing should flash on the touchscreen while it runs.
3. From the update after this one on: when an update restarts the exhibit, the touchscreen opens on the menu. After switching the
   Pi on, it still opens on the staff guide.
4. Live Weather: on "The week ahead", wait until the map has moved on a day or two, then press Back. The map fades out where it
   was, with no jump.
5. Animal Migration, slides 1 to 3: no stray pink or red dots, and no black holes in the light blue area.

# 2026-12-10 (cloud session): V5 is on main (NOTES.md items 43 to 45)

`VERSION` says V5. The updater builds the mapper (changed `WeatherAnim` and `LayerSource`). Do the checks of the two entries
below, then these, with the user:

1. On views 31, 32 and 33 and during a slide animation, the heartbeat still says about 60 fps. The picture itself changes
   30 times a second now (it was 60 on the weather views), which halves their GPU work. If the user finds the motion less
   smooth than before, start a test copy with `NEDERLAND_GPU_FPS=60` (10 to 60; NOTES.md "Useful commands", test a new
   build safely) and compare. To keep 60, export it in `scripts/start_mapper.sh` in the repo; note it in NOTES.md.
2. `top` while the week view plays: the mapper well under one core. The week's colour bands have smooth edges, no blocks.
3. `cat ~/nederland-projection/VERSION` says V5. Going back to V4: `releases/README_V5.txt` (a revert, never a reset).
4. The GPU numbers behind this are estimates from the Pi's own shader compiler run in the cloud (NOTES.md item 45). If the
   Pi gets hot (`vcgencmd measure_temp` over 75 °C) during a long weather run, write it down: a fan or heatsink is item 9.

# 2026-12-09 (cloud session): animated weather views 31-33 (NOTES.md item 44)

The updater builds the mapper (new `WeatherAnim.cpp`). Then, with the user:

1. Mapper log at start: `WeatherAnim: new weather data, 168 forecast hours ...` within 15 minutes of the livetemp start,
   and `weather views drawn on the GPU` on the first weather slide. `shader failed` means the slides show a test pattern:
   copy the log lines into NOTES.md.
2. Live Weather: Next past the two temperature slides. Wind streaks flow, the snow/rain slide sparkles only where something
   is falling, the week plays (10 s a day, darker at night). Watch the heartbeat fps on each: if it drops well below the
   animations' 60, note it; `secondsPerDay` and the cell sizes in `WeatherAnim.cpp` are the knobs.
3. `ls bin/data/weather/` has `now.png`, `week.png`, `weather.txt`; `/tmp/nederland_livetemp.log` has no
   `weather views not updated` lines. Open-Meteo is now asked for the forecast once an hour on top of the 15-minute
   readings (about 7,700 of the free 10,000 calls a day).
4. (Added 2026-12-10.) "The week ahead" slide: under the text, a row of day boxes starting with "Today", each with the high
   on top and the low below, coloured like the map; snow or rain under the days that have it. The text above fits on two
   lines with nothing cut off (the log says `slide text does not fit` if not). In the first 15 minutes after the update the
   wind slide may say "Live readings are not available yet" until the new summary is written.

# 2026-12-04 (cloud session): sounds, calibration saving, staff guide (NOTES.md item 40)

Installed by the updater with item 39 (one mapper build covers both). Then, with the user:

1. Mapper log at start: `slide sounds: 23 loaded`. Tap through a topic: each slide's sound fades in, repeats with no gap or
   dip, and fades out on Next. If the count is lower, copy the `could not open` lines into NOTES.md.
2. Calibration: plug in mouse and keyboard, press 3, nudge a corner with an arrow key, press 1. The log says
   `calibration saved`; restart the exhibit and check the nudge is still there. Nudge it back the same way.
3. Staff guide: page through all 16 pages; drawings sit beside the text, nothing cut off (the log says
   `guide text does not fit` if a page is too long on the real screen). Slide text should appear once and not move.

# 2026-12-03 (cloud session): animations drawn on the GPU instead of played as videos

The user found the animations still lagged badly. The mapper now draws them with a shader from small data pictures
(NOTES.md item 39), so no video is decoded while a slide animates. The updater copies the new `anim*.png` / `anim.txt` files
and rebuilds the mapper. Then:

1. Mapper log after a tap on Next: `animations: drawn on the GPU from data pictures (...)` once, then
   `layer N: animation on the GPU, 3 data pictures, 3.7 s` per slide. A `playing the video instead` line means a fallback; say why.
2. Look at it on the model with the user: every animated slide (views 1, 2, 7-9, 11-23) should end on its still with no jump,
   and colours should match the old videos. The shader runs at 60 fps, so motion should look smoother than before.
3. Measure while an animation plays: heartbeat fps (`cat $XDG_RUNTIME_DIR/nederland/mapper.heartbeat`, want about 60) and
   CPU in `top` (item 37 measured about 115 % with the video). For a side-by-side, restart the mapper with
   `NEDERLAND_GPU_ANIMATIONS=0` to get the videos back.
4. The time from the tap to the start of the fade (the pictures load first, about 0.1-0.2 s expected). Tell the user if it feels slow.
5. If the shader does not compile on the Pi's driver, the log says `shader failed - using the videos` with the GL error above
   it; copy that into NOTES.md and the hand-off file.

# 2026-12-02 (cloud session): Mountains topic, home screen map, picture-bar menu only

Installed by the updater; it rebuilds the mapper (views 28-30 added, `layers.resize(31)`). Nothing to do by hand except:

- **Check on the model:** the white home screen now carries Eldora's runs, the Continental Divide (dashed) and 11 named
  landmarks (`layer-images/0 Home Screen/0_home.png`). The names are squeezed across like the "You are here" plate, so
  they should read normally on the model. Tell the user if any name is unreadable or sits under the plate.
- **Menu:** Tiles, Circles and the layout switcher are gone; the picture bars are the only menu.
  `~/.config/nederland/ui_layout` is no longer read and can be deleted.
- New topic 6 Mountains and Skiing (views 28 peaks, 29 Eldora, 30 Continental Divide), with its bar photo
  `button-pictures/6 Mountains and Skiing.jpg`.
- The Live Temperature bar now has its own picture (`button-pictures/5 Live Temperature.png`, a real hot afternoon,
  8 Jul 2026 4 PM, 46 to 79 F) instead of the current live map, which on a calm day is one colour.
- The home screen also has approximate contour lines every 500 ft. Re-running `make_ski_landmarks.py` needs numpy,
  scipy and scikit-image, which the Pi may not have; the picture in the repo is the one to use.
- View 13 (land that fills Barker) now shows Eldora's ski runs in white; its animation was rebuilt. Views 24-27 show
  North and South Arapaho Peak as two small triangles.
- If you run `make_story_pictures.py water` or `make_glacier_timeline.py` on the Pi, they now import
  `make_ski_landmarks.py`, which reads `map-data/osm_ski_landmarks.json` (in the repo).
- Views 28-30 have slide sounds, remixed from existing ones (`audio/make_slide_sounds.py --remix`).

# For the Pi session: FIRST, reconnect the clone to GitHub (2026-11-30, 19:20)

**Do this before anything else in this file, and before any other git work.** Until it is done, the Pi installs
nothing from GitHub.

**What happened:** on 2026-11-30, after 14:58, the history of `main` on GitHub was rewritten (every commit has a new id;
`CLAUDE.md` is now `NOTES.md` in every commit; `v2-final` and `v3` were rewritten the same way). The clone in `~/nederland-mapper`
still has the old history, so `git pull` fails ("refusing to merge unrelated histories" or "divergent branches") and the updater
logs `update: main cannot fast-forward; needs a person`. The last commit of the old history is `8cd2d0c`; its files are the same
as the new `4fb90a2` apart from the rename.

**Steps** (tell the user what you find at step 2 before step 4):

1. `cd ~/nederland-mapper && git fetch origin`
2. Check that nothing would be lost:
   - `git status --porcelain` prints nothing, and
   - `git rev-parse --short main` prints `8cd2d0c` (or another commit that is already on GitHub under its old id), and
   - `git log --oneline --all --not origin/main | head` shows only old-history commits the user already pushed.
   If anything else shows up (local edits, commits made on the Pi that never reached GitHub), **stop and ask the user**.
   Save such work first: `git branch pi-unpushed-<date>` and `git stash` for uncommitted edits.
3. Keep a copy of the old history: `git branch old-history-20261130 main`
4. Move to the new history: `git switch main && git reset --hard origin/main`
   (only after step 2 came out clean; this is the step that makes the Pi's `main` match GitHub again).
5. Install: `~/nederland-projection/scripts/update_from_github.sh`, then check `grep -a update: ~/nederland-projection/logs/events.log | tail`.
   - It builds the mapper (slide animations, NOTES.md item 35; several minutes). The build log is `/tmp/nederland_build.log`.
   - **Expected on the first run:** `copying failed ... will try again`. The updater that runs is still the old installed copy,
     and it tries to copy `CLAUDE.md`, which no longer exists. It has already installed the new scripts by then, so
     **run it a second time**; that run should end with `installed 8711954` (or newer).
6. `~/.config/nederland/deployed_commit` should now hold a new-history id. Leave the clone clean and on `main`.
7. **Ask the user about `~/CLAUDE.md`.** The updater now installs the notes as `~/NOTES.md`; `~/CLAUDE.md` stays as the old copy
   and will go stale. Claude Code only loads `CLAUDE.md` by itself. One option: replace `~/CLAUDE.md` with the single line
   `@NOTES.md`, so it loads the current notes. Do not decide this alone.
8. Then carry on with the next section (slide animations).

Never push the old history back to GitHub, and never force push.

# For the Pi session: slide animations play once on Next (cloud session, 2026-11-30 evening)

Running plan item 35 has what changed. The updater installs it and builds the mapper (`LayerSource`, `ofApp`, `main.cpp`).
Please check, with the projector on:

1. The build log `/tmp/nederland_build.log` has no errors, and `~/nederland-projection/animations/` holds 18 folders with `loop.mp4`.
2. GStreamer can decode H.264: `gst-inspect-1.0 avdec_h264 || gst-inspect-1.0 v4l2h264dec`. If neither exists:
   `sudo apt install gstreamer1.0-libav` (a script for the user, rule 6).
3. Open Animals and tap Next through it: each picture should build up once and then stay; Back shows the finished picture at once.
   The mapper log should say `layer 15: playing .../15_elk_winter/loop.mp4` and no `could not open`.
4. Smoothness: heartbeat fps while playing (`cat $XDG_RUNTIME_DIR/nederland/mapper.heartbeat`), CPU in `top`, and whether the tap
   makes the projector stutter while the video opens. If decoding is too slow, tell the user before changing anything; a smaller
   encode (for example 960x540) is the first thing to try, made by the cloud side.

# For the Pi session: VERSION 3 is on main (cloud session, 2026-11-30)

- V3 = V2 plus an overhaul pass: wording, touchscreen refinements, `DESIGN.md`, a slide text check in the updater. Details: NOTES.md
  "VERSION 3" and Running plan item 34. Nothing to build; the updater installs it.
- Marker branches, keep them: `v2-final` (last V2 commit), `v3` (the V3 merge). `cloud/v3-overhaul` is merged and can be deleted. Going back to V2: `releases/README_V3.txt`.
- Please check on the real touchscreen: finger taps on Home and the language button, the first slide of a topic (no Back button),
  the staff guide in one colour, and that no slide logs "does not fit" with the Pi's fonts.
- Two open findings the user has not decided on: the staff guide shows to visitors for up to 2 minutes after every automatic restart;
  the updater checks only the syntax of `nederland_control.py`, so a run-time error there would install.

# For the Pi session: merge through GitHub, then add the glacier timeline (cloud session, 2026-11-23/24)

> **All of this file (sections 0 to 5) was done on 2026-11-30; see `FOR_CLOUD_SESSION.md`, "Start here".** It is kept as a record.
> Put new requests to the Pi session above this note, as a dated section.

Start with section 0. It replaces the USB stick as the way files move between the Pi and the cloud session.

## 0. Merge your UI changes with the cloud changes through GitHub (2026-11-24)

The user's plan: the Pi's UI changes and the cloud session's changes meet in the private repo
`aerocreative/Nederland-Mapper`, and you merge them. Facts about the repo you need:

- Commit `d77f7dd` is the Pi exactly as of the 2026-11-11 23:39 backup (V2 plus the three changes of hand-off entry 9).
  Everything on `main` after it came from the cloud session: the glacier timeline (PR #1) and a wording pass
  (`cloud/merge-guide`). Use `d77f7dd` as the base for your side so git sees two sets of changes from one starting point.
- The repo only holds part of the project. It has no `nederland_control.py`, no `NederlandMapper/` sources, and only
  one of the scripts. Your UI changes in those files cannot conflict with anything; they arrive as new files.
- Paths in the repo: `nederland-projection/...` mirrors `~/nederland-projection/...`, except the map spec, which is
  `nederland-map-spec.md` at the repo root (your `MAP_SPEC.md`), and your `NOTES.md`, which is
  `nederland-projection/NOTES.md`. The release READMEs are in `releases/`, the p5 sketch in `p5/Code.txt`.

Steps:

1. Access. The repo is private. The user signs in (`gh auth login`, or an SSH key added to their GitHub account);
   you cannot type the password. Then `git clone https://github.com/aerocreative/Nederland-Mapper ~/nederland-mapper`.
2. Branch from the shared base: `git -C ~/nederland-mapper switch -c pi-ui d77f7dd`.
3. Copy your current files into the clone (`rsync -a`), mapped as above. Add the rest of the project as new files:
   `controller/`, `NederlandMapper/` (sources, `addons.make`, `config.make`, `Makefile`, `bin/data/*.default.xml`;
   not the binary, `obj/`, `mapping_backups/` or logs), `scripts/`, `system/`, `autostart/`, `icons/`, `README.md`,
   `VERSION`, the addon patch diff. Leave out `logs/`, `update-backups/`, `map-data/` (cached OSM data, refetchable),
   pictures, zips, `__pycache__`, and anything with a key. Before committing, run
   `git diff --cached | grep -niE "apikey|api_key|token|password|secret"` and show the user any hit.
4. Commit on `pi-ui` ("Pi state <date>: UI changes ..."), then `git merge origin/main`.
5. Conflicts, if any, resolve like this:
   - `controller/exhibit_content.py`: keep your UI fields and layout changes and also keep the cloud side's four new
     Water slides, the `"timeline"` field and the updated Water sources. Visitor wording follows the user's rules at the
     top of the file; every fact must still be in `SOURCES.md`.
   - `nederland-map-spec.md`: the cloud side wins for the footprint, formula, layer sources and the glacier section;
     your side wins for "Pi software state", calibration and Pi open items.
   - `NOTES.md`, `HOW_IT_WORKS.md`, `FOR_CLOUD_SESSION.md`: yours win (they are your record); then apply section 4.
   - `SOURCES.md`: keep both sides' rows.
6. Do sections 1 to 3 below on the merged code. If your new UI no longer has `_build_detail` / `_draw_key`, the code
   in section 2 is a sketch: what must hold is that a slide with `"timeline": "arapaho"` shows `GlacierTimeline` where
   its key would go, sends `/layer` only when the view changes, keeps the year across a language switch and starts
   at 1900 after any other navigation.
7. Copy the merged tree back to the running project with `rsync -a --checksum` (never plain `rsync -a` or `cp`
   into the oF app folder: a new mtime on `std_compat.h` forces a full rebuild). Rebuild, test, `stop_all.sh`.
8. Push `pi-ui`, open a PR into `main` and merge it, then pull `main` (the user's rule: "push" means the change ends
   up merged into `main`, not left on a branch). Update the "Not in this repo yet" list in `README.md` in the same PR.

From then on the repo is the hand-off: commit there instead of writing loose files to the stick, and record what
changed in `FOR_CLOUD_SESSION.md` as before.

## Files in the glacier package

| File | Goes to | Contents |
|---|---|---|
| `controller/glacier_record.py` | `~/nederland-projection/controller/` | new: Arapaho's measured areas 1900, 1960, 1973, 1999 and their sources (no dependencies) |
| `controller/glacier_timeline.py` | `~/nederland-projection/controller/` | new: Tkinter widget, the animated timeline (Tk only, no PIL) |
| `controller/exhibit_content.py` | `~/nederland-projection/controller/` | changed: four new Water slides after "Five small glaciers", new `"timeline"` slide field, Water sources updated. Nothing else changed (diff against yours first) |
| `scripts/make_glacier_timeline.py` | `~/nederland-projection/scripts/` | new: draws views 24-27 (PIL); run on the Pi or use the PNGs below |
| `layer-images/24 Glacier - 1900/` ... `27 Glacier - 1999/` | `~/Desktop/Nederland Layer Images/` | the four pictures, already made |
| `SOURCES.md`, `MAP_SPEC.md` | `~/nederland-projection/` | five new rows under Water & Glaciers; new views 24-27 and a "Glacier timeline" section |
| `preview/` | nowhere | screenshots and a GIF for the user |

## 1. Mapper: views 24 to 27

`LayerSource.cpp`: add four entries to the `layers` vector after 23, same pattern as the others, names
"Glacier 1900", "Glacier 1960", "Glacier 1973", "Glacier 1999" (ids 24, 25, 26, 27). `/layer` must accept 0-27
(the range check follows the vector size; if it does not, widen it). Rebuild app-only (`make JOBS=-j3`, keep
`std_compat.h`'s mtime, sync with `rsync -a --checksum`). Copy the four folders into the Desktop folder; `STATUS.txt`
should list views 24-27 OK.

The animation itself needs no mapper change: the widget sends `/layer` at each measured year and the existing
cross-dissolve (0.8 s) does the blending. Leave `/fade` alone.

## 2. Controller: show the widget on slides with `"timeline"`

In `_build_detail`, where a slide's key strip is drawn (`_draw_key`), do this instead when
`slide.get("timeline") == "arapaho"`:

```python
from glacier_timeline import GlacierTimeline   # at the top of the file

# in _build_detail, for the slide being shown:
if slide.get("timeline") == "arapaho":
    self.timeline = GlacierTimeline(
        key_area,                          # the frame the key strip would use
        lang=self.lang,
        on_view=self._timeline_view,       # see below
        start_year=getattr(self, "timeline_year", None),
        theme={"bg": PANEL_BG, "fg": TEXT_FG, "muted": MUTED_FG,
               "accent": layer["color"], "font": FONT_FAMILY},   # your real names
    )
    self.timeline.pack(fill="both", expand=True)
else:
    self.timeline = None
    ... draw the key as now ...
```

```python
def _timeline_view(self, view):
    # Same rule as slides: only send when the view changes, and remember it so the
    # link watch re-sends it after a mapper restart.
    if view != self.current_layer:
        self.current_layer = view
        self.send_layer(view)              # your existing OSC send
```

Keep the place across a language change: before the detail page is rebuilt for the other language,
`self.timeline_year = self.timeline.year() if self.timeline else None`. Clear `self.timeline_year = None` when the
visitor goes to another slide, Home, or the idle reset, so the timeline starts at 1900 next time.

Leaving the slide (Back, Next, Home, idle reset, language rebuild) destroys the widget, and its `<Destroy>` handler
cancels its timer, so nothing else needs stopping. The next slide sends its own `view` (27), as slides already do.

Space: the widget needs about 150 px height and 700 px width; it was tested at 780 x 199 and 720 x 150 (EN and ES).
The slide text is 29 words (EN) and 26 (ES), so it should stay at 30 px with room left for the widget. If the fit
code shrinks the text, give the widget a fixed height of 160 instead of `expand=True`.

The idle reset: the widget does not count as a touch and does not keep the screen awake. A visitor who walks away
mid-animation gets the normal reset after `IDLE_RESET_S`.

## 3. Check

- `harness/tour2.py` (or its successor): all Water slides EN + ES, the new ones included, fit at 30 px.
- On the timeline slide: plays by itself, `/layer` 24, 25, 26, 27 in that order, holds 3.5 s on 1999, back to 24;
  tap 1960 = pauses on 1960 and sends 25; Play continues; Español keeps the year; Next sends 27 and the timer stops
  (no more `/layer` from the widget in the log).
- Scrot of HDMI-1 on views 24 and 27: a small round white disc at the Arapaho cirque, a ring around it on 27.
- Then `stop_all.sh`, update NOTES.md, FOR_CLOUD_SESSION.md, backup to the stick.

## 4. Wording pass on the Pi's own docs (user request, 2026-11-24)

The user asked for a pass over all project text to remove AI-sounding writing. The cloud session edited the files it
owns (MAP_SPEC.md, this file, the glacier scripts). The copies of your files in the project are mirrors that your next
backup overwrites, so make these changes on the Pi. Facts stay as they are; only wording changes.

- Everywhere in `NOTES.md` and `HOW_IT_WORKS.md`: no em dashes (—). Replace each with a period, comma, colon or
  parentheses, whichever fits the sentence. Leave dashes inside code, commands and paths alone.
- `HOW_IT_WORKS.md`:
  - Title: `# Nederland Topographic Projection: how it works`.
  - "The projector notices new pictures **within a few seconds** — no restart." -> "The projector notices new
    pictures **within a few seconds**, with no restart."
  - "Run `~/nederland-projection/scripts/status.sh` in a terminal — it shows" -> "... in a terminal. It shows".
  - Restore step 5: "(... to rebuild: `make JOBS=-j3` there — it takes a long time the first time)" -> "(... to
    rebuild: `make JOBS=-j3` there; the first build takes a long time)".
  - Daily use, Exit bullet: delete the repeated "(Exit needs a mouse **and** keyboard plugged in.)"; the bullet
    already says so.
- `NOTES.md`: title `# Nederland Topographic Projection: project context`; session headings like "Session 2026-11-02
  — live temperature ..." become "Session 2026-11-02: live temperature ...".
- The visitor text in `exhibit_content.py` was checked and needs no change; it already follows the user's rules.

## 5. Live temperature: switch from Synoptic to Open-Meteo (user request, 2026-11-30)

The user moved the p5 sketch to Open-Meteo (`p5/weather_open_meteo.js`) and wants the Pi's layer 5 on the same
source. `live_temperature.py` is not in the repo, so the cloud session wrote the fetch part as
`scripts/open_meteo.py` (standard library only, no key) and left the script change to you.

1. Run `python3 -I scripts/open_meteo.py --selftest`, then `python3 -I scripts/open_meteo.py`: 64 lines, temperatures
   in a sensible range. If the Pi gets HTTP 429 or "limit exceeded", stop and tell the user.
2. In `live_temperature.py`, replace the Synoptic fetch with `open_meteo.fetch()`. Each grid point is
   `{"lat", "lon", "temp_f", ...}`: feed `lat`, `lon`, `temp_f` to the IDW code exactly as you fed stations. The
   64 points are regular, so IDW stays the right tool; keep the 1°F bands and colours.
   - The footprint in `open_meteo.py` (`MODEL_W/E/S/N`) must match the script's. Import the script's values if that
     is simpler than keeping two copies.
   - Remove the key loading, the "missing key, wait 5 min" branch and the `radius=` query. Keep the failure rule: on
     any exception keep the old picture and retry in 60 s.
   - Refresh every 15 minutes instead of 10 (Open-Meteo's current values change every 15 minutes; the sketch uses 15).
     That is 96 calls a day, far under the 10,000 free limit.
   - Stop drawing the ringed station dots: grid points are not stations.
   - `--demo` still works without network.
3. Summary JSON and `live_summary()` in the controller: change "at 15 stations" to the range alone, for example
   "Latest readings (4:38 PM): 33°F to 51°F" / the Spanish to match. Change "No new readings since" only if the
   wording reads wrong; it still fits.
4. `exhibit_content.py` from the repo already has the new slide text, the Sources line (Open-Meteo, NOAA GFS and HRRR,
   every 15 minutes) and no "Weather station" key entry. Merge it like the other cloud changes, then check temperature
   slide 1 still fits (it was the tightest slide at 26 px).
5. Once it runs: delete `~/.config/nederland/synoptic_key` only if the user says so. Update NOTES.md (live
   temperature section, layer table row 5, Running plan), HOW_IT_WORKS.md (button 5 section, API key line) and
   FOR_CLOUD_SESSION.md. `stop_all.sh`, backup, push.

Note for the user's records: Open-Meteo GFS is model data (GFS about 13 km, HRRR 3 km), not station readings. Over
mountain terrain it is smoother than the old station map and will not show a single odd station. The old 71°F
outlier problem goes away with it.

## Things the user should know (also told them in the chat)

- Only Arapaho has a measured area series in the sources used, so only Arapaho animates. The other four glaciers keep
  their view-11 dots on the "Five small glaciers" slide.
- The disc is the true area at the model's scale but not the glacier's shape (no outlines for those years are on hand).
  On an 18 in model it shrinks from about 12.5 mm to 8.6 mm across. That is small, so the touchscreen shows the same
  two shapes large.
- Nothing is interpolated: between 1900 and 1960 the model keeps showing 1900 until the play head reaches 1960.
- Spanish of the four new slides is a translation by the cloud session and needs the native-speaker read like the rest.

# For the cloud session ("Projection Mapping Software")

Written by the Pi session (Claude Code on the Raspberry Pi). This file is the hand-off: what changed on the Pi since
you last saw it, which of your stored files are now out of date, and what would be useful from you. The Pi session
rewrites it at the end of every working session and `backup_to_usb.sh` copies it to the stick, so the copy on the
stick is always the current one. Newest entry first.

**Last updated: 2026-11-30 14:00. GitHub `main` is now the source of everything; see the newest entry.**

## NEWEST: work through GitHub (2026-11-30)

- The user wants everything stored on GitHub (`aerocreative/Nederland-Mapper`) and all changes made there. The USB stick is only a backup now.
- The Pi's UI, staff guide, mapper sources, scripts, pictures, cached OSM data and mapping record are in the repo (PR #4 and the PR after it).
- The Pi installs `main` by itself within 5 minutes. Pictures go in `layer-images/<number> <name>/`; delete the old picture of a
  view in the same commit, because the newest file in a folder wins. New views also need `LayerSource.cpp`.
- The glacier timeline is live (28 views, 0-27). Your spec won the only conflict.
- PR #3 (Open-Meteo) is merged with the Pi side of section 5 done; the wording pass of section 4 is done too.

## How to bring your stored files up to date

Everything is on the stick. Take the **newest** `NederlandProjection_<date>_<time>.zip` (the dated one, not the V1 or V2
release zips) and the loose files next to it.

| On the stick | What it is | What to do with it |
|---|---|---|
| `FOR_CLOUD_SESSION.md` | this file | read first |
| `CLAUDE.md` | the Pi's full record: V2 section near the top, Running plan with dates | replace your copy |
| `HOW_IT_WORKS.md` | operator guide, rewritten for V2 | replace your copy |
| `SOURCES.md` | every fact on the slides with its source and web address; V1 facts dropped as unverified | new, store it |
| `MAP_SPEC.md` | the Pi's copy of your spec with a V2 note at the top | compare, then update your master (list below) |
| newest dated zip | whole project, mapper as built, all layer pictures, system config | replace the older zip you hold |
| `NederlandProjection_V1.zip`, `NederlandProjection_V2.zip` + READMEs | frozen releases | keep as references, do not edit |
| `Code.txt` | the p5.js temperature sketch, API key blanked | unchanged |

Inside the zip, the files that matter most to you:

- `nederland-projection/controller/exhibit_content.py`: **all visitor text, map keys and sources** (new in V2).
- `nederland-projection/controller/nederland_control.py`: the touchscreen app (large parts rewritten).
- `nederland-projection/scripts/make_story_pictures.py`: makes the slide pictures 11-16 and 21-23 (new).
- `nederland-projection/scripts/make_infrastructure_map.py`, `live_temperature.py`: changed.
- `nederland-projection/NederlandMapper/src/LayerSource.cpp`: 24 views now.
- `layer-images/Nederland Layer Images/`: every picture as installed, folders 1-4 and 6-23, plus `STATUS.txt`.

Files you may still hold that no longer exist on the Pi: `controller/legends.json` (deleted; the keys are per slide in
`exhibit_content.py`), and the page text inside `nederland_control.py` (`LAYERS` with `pages`; moved to `exhibit_content.py`).

## What changed on the Pi since your last package (2026-11-11 17:25)

**2026-11-30 13:40, Pi desktop settings only.** The touchscreen (DSI-1) is now the main screen from login, with or without the
projector (`~/.xsessionrc`, CLAUDE.md item 30). The taskbar was restored. No app code, text or picture changed; nothing for you to
update except CLAUDE.md. Also note CLAUDE.md item 29: a GitHub merge is started and blocked on login.

- **2026-11-20 Projection rotated 90° counterclockwise on the model** (user request). Only the saved mapping changed:
  the quad's texture coordinates are now (1,0) (1,1) (0,1) (0,0) instead of (0,0) (1,0) (1,1) (0,1). Every picture is
  still made north-up at 1280x720 exactly as before; do NOT rotate your pictures. Picture north now lands on the quad's
  left edge (projector-left).

- **2026-11-12 Staff guide at launch** (user: "when nederland projection v2 launches, there is a guide that walks a museum
  staff member through how the app works, how to set up the raspberry pi and projector, and how the projection mapping
  software works"). New file `controller/staff_guide.py` (4 parts, 23 pages, English only); `nederland_control.py` shows it
  after the loading screen, "Start the exhibit" leaves it, 2 minutes untouched starts the exhibit, reopened by holding the
  home title 3 s or "? Staff guide" in the admin strip. No mapper or picture change. Your copies of `nederland_control.py`,
  `HOW_IT_WORKS.md` and `CLAUDE.md` are out of date. Useful from you: a check that the projector set-up page matches the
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

- "Pi state ... as of the USB backup 1407": now V2, see `CLAUDE.md`.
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

None: this file was started 2026-11-11 with V2. Before that the hand-off was the Running plan in `CLAUDE.md`.

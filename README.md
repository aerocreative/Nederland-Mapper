# Nederland Mapper

Projection-mapped topographic model of the Nederland, Colorado area, built for Wild Bear Nature Center. A Raspberry Pi 4 drives a 7" touchscreen and a projector. Visitors tap a topic on the touchscreen, and the projector lights up the matching map layer on the 3D-printed terrain: foliage by elevation, water and glaciers, animal migration, Nederland infrastructure and live temperature.

This repo holds the project's written record and the source files kept outside the Pi. As of the 2026-11-11 23:39 backup, the Pi runs V2.

## What's here

| Path | What it is |
|---|---|
| `nederland-map-spec.md` | Master map spec: the model's exact footprint, the lat/lon to pixel formula, every layer's data source, the "You are here" marker, open items |
| `nederland-projection/CLAUDE.md` | The Pi's full technical record: architecture, setup, build notes, running plan |
| `nederland-projection/HOW_IT_WORKS.md` | Operator guide for whoever looks after the exhibit |
| `nederland-projection/SOURCES.md` | Every fact on the slides with its source and web address |
| `nederland-projection/FOR_CLOUD_SESSION.md` | Hand-off notes from the Pi session: what changed and what's still open |
| `nederland-projection/controller/exhibit_content.py` | All visitor text (English and Spanish), map keys and source lists |
| `nederland-projection/scripts/make_story_pictures.py` | Builds the single-slide pictures (views 11 to 16 and 21 to 23) from the full layer pictures |
| `nederland-projection/scripts/open_meteo.py` | Open-Meteo fetch for the Pi's live temperature layer (no API key). Steps to switch the Pi over: `FOR_PI_SESSION.md` section 5 |
| `p5/weather_open_meteo.js` | Current p5.js weather sketch: Temperature and Wind modes, Open-Meteo GFS data on an 8 x 8 grid over the model footprint, no API key. Paste into the p5 editor as `sketch.js`; set `PI_FRAME = true` for a 1280 x 720 canvas |
| `p5/Code.txt` | The original p5.js live temperature sketch (Synoptic Data), API key removed. The Pi's `live_temperature.py` still uses Synoptic until the Pi session does section 5 of `FOR_PI_SESSION.md` |
| `releases/README_V1.txt`, `README_V2.txt` | Notes and SHA-256 checksums for the frozen V1 and V2 release zips |

## Not in this repo yet

- The rest of the Pi project: `nederland_control.py`, the NederlandMapper openFrameworks sources, the other scripts and the system config. They're inside the Pi's dated backup zip on the USB stick.
- Layer pictures, the CartTerra DEM and STL files, and the release zips.
- Any API key. The Open-Meteo sketch needs none; the Synoptic key lives on the Pi in `~/.config/nederland/synoptic_key`.

## Ground rules for the projection

- Every layer covers exactly the footprint in `nederland-map-spec.md` at 1280 x 720. Black means no light.
- Nothing projected carries text: no legends, titles, credits or numbers. Map keys live on the touchscreen.
- The "You are here" marker is drawn by the mapper at pixel (944, 417), never baked into a picture.

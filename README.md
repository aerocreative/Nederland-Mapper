# Nederland Mapper

Projection-mapped topographic model of the Nederland, Colorado area, built for Wild Bear Nature Center. A Raspberry Pi 4 drives a 7" touchscreen and a projector. Visitors tap a topic on the touchscreen, and the projector lights up the matching map layer on the 3D-printed terrain: foliage by elevation, water and glaciers, animal migration, Nederland infrastructure and live temperature.

> **Pi: `main` was rewritten on 2026-11-30 and the Pi's clone cannot pull until it is reconnected.** Follow
> "FIRST, reconnect the clone to GitHub" at the top of [`nederland-projection/FOR_PI_SESSION.md`](nederland-projection/FOR_PI_SESSION.md).

This repo holds the whole project, and the Pi installs `main` from it. **Cloud session: read `nederland-projection/FOR_CLOUD_SESSION.md`, "Start here", first.** Always start from a fresh `main`.

## What's here

| Path | What it is |
|---|---|
| `nederland-map-spec.md` | Master map spec: the model's exact footprint, the lat/lon to pixel formula, every layer's data source, the "You are here" marker, open items |
| `nederland-projection/NOTES.md` | The Pi's full technical record: architecture, setup, build notes, running plan |
| `nederland-projection/HOW_IT_WORKS.md` | Operator guide for whoever looks after the exhibit |
| `nederland-projection/SOURCES.md` | Every fact on the slides with its source and web address |
| `nederland-projection/FOR_CLOUD_SESSION.md` | Hand-off notes from the Pi session: what changed and what's still open |
| `nederland-projection/controller/exhibit_content.py` | All visitor text (English and Spanish), map keys and source lists |
| `nederland-projection/scripts/make_story_pictures.py` | Builds the single-slide pictures (views 11 to 16 and 21 to 23) from the full layer pictures |
| `nederland-projection/scripts/open_meteo.py` | Open-Meteo fetch for the Pi's live temperature layer (no API key). |
| `p5/weather_open_meteo.js` | Current p5.js weather sketch: Temperature and Wind modes, Open-Meteo GFS data on an 8 x 8 grid over the model footprint, no API key. Paste into the p5 editor as `sketch.js`; set `PI_FRAME = true` for a 1280 x 720 canvas |
| `p5/Code.txt` | The original p5.js live temperature sketch (Synoptic Data), API key removed. The Pi moved to Open-Meteo on 2026-11-30 |
| `releases/README_V1.txt`, `README_V2.txt` | Notes and SHA-256 checksums for the frozen V1 and V2 release zips |
| `layer-images/`, `button-pictures/` | The Pi's layer pictures and menu photos (installed to the Desktop) |
| `examples/live-weather/` | Videos of the Live Weather slides in action (projector beside touchscreen, made-up weather); not installed on the Pi |
| `pi-state/` | Record of the saved projection mapping and desktop configuration; not installed automatically |

## How changes reach the Pi

This repo is the single home of the project. Merge a change into `main` and the Pi installs it within about 5 minutes
(`nederland-projection/scripts/update_from_github.sh`). It is checked and built first; if that fails the Pi keeps what it has.
Don't edit files on the Pi directly.

## Not in this repo

- The CartTerra DEM and STL files, the release zips, the mapper binary, logs and `update-backups/`.
- Any API key. Open-Meteo needs none.

## Ground rules for the projection

- Every layer covers exactly the footprint in `nederland-map-spec.md` at 1280 x 720. Black means no light.
- Nothing projected carries text: no legends, titles, credits or numbers. Map keys live on the touchscreen. One exception (2026-12-02): the home screen picture (view 0) names its landmarks.
- The "You are here" marker is drawn by the mapper at pixel (944, 417), never baked into a picture.

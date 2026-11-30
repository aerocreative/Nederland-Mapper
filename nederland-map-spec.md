# Nederland map spec (copy for the Pi)

> **V2 note from the Pi session (2026-11-11 22:15).** The touchscreen now shows slides, and each slide projects its own
> picture: mapper views 11-23 in addition to 0-10. Views 11-16 and 21-23 are DERIVED on the Pi from the full pictures 2, 6
> and 1 by colour (`scripts/make_story_pictures.py`); 17-20 are drawn from OpenStreetMap (`make_infrastructure_map.py --all`).
> The live temperature picture no longer carries numbers or a time stamp. Map keys are per slide in
> `controller/exhibit_content.py`; `legends.json` is gone. Cleaner slide pictures made from the source data (single-feature
> renders of the water layer, elk summer range without the winter range drawn over it) would be welcome from the cloud session:
> same footprint, 1280 x 720, no text, dropped into the numbered folder.

This is the map and data reference for the exhibit, kept as the project doc "nederland-map-spec" in the user's
Claude project "Projection Mapping Software" (the cloud session that makes the layer pictures). This copy was
written 2026-11-11 from the USB backup of 14:07. The cloud copy is the master for the footprint and layer sources;
this file is the master for nothing, so when the two differ, tell the user rather than editing this one.

The single source of truth for the printed terrain model and every projected graphic layer. All layers must be rendered to exactly this footprint.

Status: LOCKED to the CartTerra export of 2026-11-10 (session d63793eb-7925-46b1-a876-50488301ede7). The extent below is read from that export's DEM GeoTIFF, so it describes what was actually printed.

Pi state in this document: as of the USB backup NederlandProjection_2026-11-11_1407.zip (the Pi's own CLAUDE.md of the same time is the detailed record for software on the Pi).

## Footprint (as exported)

- Projection: Web Mercator, EPSG:3857 (CartTerra's native projection; north up)
- DEM grid: 335 x 336 px at 94.1094 m (Mercator units) per pixel

| Edge | EPSG:3857 | Lat / Lon |
|---|---|---|
| West | X = -11768878.90 | -105.721638 |
| East | X = -11737352.26 | -105.438429 |
| North | Y = 4880289.21 | 40.098657 |
| South | Y = 4848668.45 | 39.881027 |

- Mercator size: 31,526.6 m wide x 31,620.8 m tall (ground size about 24.1 km x 24.2 km)
- Elevation range: 2,257 m (east edge, Boulder Canyon side) to 4,108 m (North Arapaho Peak, 40.0265, -105.6510); relief 1,851 m
- Edge slivers: 576 DEM pixels along the four edges (max about 4 px deep) are no-data, because the uploaded footprint (v1, a UTM square tilted 0.4 degrees) did not fill the north-aligned box. Graphics should still be rendered to the full box above; those slivers are just base-level notches on the model edges.

## Physical model

- Source mesh: CartTerra STL, 1x terrain height (607.9 x 610.0 x 311.8 mm)
- Print mesh: nederland_24in_3in-tall.stl, Z rescaled by Claude
  - 607.9 mm x 610.0 mm x 76.2 mm (23.93 x 24.02 x 3.00 in)
  - Base: 7.1 mm; terrain relief: 69.1 mm (about 1.5x true-scale vertical)
  - Origin: bottom-left (southwest) corner of the base at (0, 0, 0); X east, Y north, Z up, millimeters
- Horizontal scale: about 1:39,700 on the ground (1 mm on the model is about 39.7 m)
- Tiling: 2 x 2 tiles of about 304 x 305 mm, cut in PrusaSlicer at X = 303.94 mm and Y = 305.0 mm; printed on a Prusa XL

## Converting a location to a position on the map

Convert (lat, lon) to Web Mercator: X = 6378137 * radians(lon); Y = 6378137 * ln(tan(45deg + lat/2)). Then:

- fraction across from west edge: fx = (X + 11768878.90) / 31526.65
- fraction up from south edge: fy = (Y - 4848668.45) / 31620.76
- position on the model in mm: (fx * 607.89, fy * 610.00)

Reference: Nederland town center (39.9614, -105.5108) is fx = 0.744, fy = 0.369, which is 452 mm from the west edge and 225 mm from the south edge (17.8 in, 8.9 in).

## Graphic layers

- Render each layer as an image in EPSG:3857 covering exactly the extent above, north up. Aspect ratio 31526.65 : 31620.76 (0.9970). Working canvas: 2680 x 2688 px (8 px per DEM cell).
- Deliver to the Pi as 1280 x 720 (the LayerSource FBO size; the picture is stretched to the FBO, and the ofxPiMapper quad on the model's corners undoes the stretch).
- Black = no light. Text uses a black outline.
- In ofxPiMapper, calibrate one quad to the model's four base corners; all layers share it.
- Optional refinement: pre-warp layers using the DEM and the projector's position to cancel sideways shift on tall terrain. Model Z for this = 7.1 mm + (elevation - 2256.9 m) * 0.03733 mm/m.
- Scripts on the Pi that draw their own pictures (`live_temperature.py`, `make_infrastructure_map.py`) carry the footprint as `MODEL_W/E/S/N` in lat/lon and use the same Web Mercator mapping straight to 1280 x 720. If the footprint ever changes, change it in both.

### Where pictures go on the Pi

- Desktop folder `~/Desktop/Nederland Layer Images/`, one numbered sub-folder per mapper layer (one or two digits); file names are free, the newest picture in a folder wins, hot-reloaded within seconds; `STATUS.txt` there reports what each view uses.
- Mapper layers and what each shows as of the 14:07 backup:

| Layer | View | Picture on the Pi |
|---:|---|---|
| 0 | Idle | none (plain white) |
| 1 | Foliage by Elevation | `1_foliage.png` |
| 2 | Water and Glaciers | `2_water.png` (on the stick, not yet copied to the Pi) |
| 3 | Animal Migration (overview) | `3_wildlife.png` |
| 4 | Nederland Infrastructure | `4_infrastructure.png` (generated on the Pi) |
| 5 | Live Temperature | `bin/data/layers/5_live_temperature.png` (generated every 10 min; no Desktop folder) |
| 6 | Wildlife - Elk | `3_wildlife_elk.png` |
| 7 | Wildlife - Moose | `3_wildlife_moose.png` |
| 8 | Wildlife - Mule Deer | `3_wildlife_mule_deer.png` |
| 9 | Wildlife - Black Bear | `3_wildlife_black_bear.png` |
| 10 | Wildlife - Bighorn Sheep | `3_wildlife_bighorn.png` |

### Legends: NOT on the projection (decided by user, 2026-11-10)

- Projected frames carry map colour only: no legend, title or source credit.
- Legend information is shown on the Pi's touchscreen by the controller app, from `controller/legends.json` (keyed by mapper layer number; items have en, es, color, style = solid / hatch / outline / line, angle for hatches; notes in en and es).
- The legend page heading is "Map key" / "Clave del mapa". The user dislikes the phrase "What the colors mean"; do not use it.
- Entries exist for layers 1, 3, 4 and 6 to 10. Layer 2 (water) and layer 5 (live temperature) have none. The water frame from the earlier session has not been checked for a drawn-in legend.
- Exception still in place: the live temperature picture draws station temperatures and a "count · time" stamp on the model.

### "You are here" marker (live on the Pi since 2026-11-11)

- Wild Bear Nature Center's new permanent building (after the Oct 9, 2025 Caribou Village fire destroyed the downtown interim center): Wild Bear's 5 acres on the SE corner of Mud Lake Open Space, north side of Indian Peaks Drive (CR 128) at Highway 72 (Peak to Peak). Address used by Wild Bear: 88 Indian Peaks Dr / 60 Indian Peaks Rd, Nederland.
- Exact coordinates (pin dropped by user, 2026-11-10): 39.972597, -105.512752
  - EPSG:3857: X = -11745625.80, Y = 4861961.02
  - fx = 0.7376, fy = 0.4204
  - On the model: 448.4 mm from the west edge, 256.4 mm from the south edge (17.65 in, 10.10 in). That is about 1.25 km north and 0.17 km west of the town-center reference.
  - Working canvas (2680 x 2688, origin top-left): pixel (1977, 1558). Pi 1280 x 720 frame: pixel (944, 417).
- Do not use 39.9598, -105.5094 (event-page metadata; that is downtown, the old site).
- How it is drawn: by the projector program on top of every view including the white idle screen, NOT baked into any picture. `LayerSource::drawMarker()`: red dot with black and white rings and a black plate reading "You are here / Usted está aquí", at pixel (944, 417). Move or hide it with `export NEDERLAND_YOU_ARE_HERE="x,y"` (or `="off"`) in `scripts/start_mapper.sh`.
- Do not draw the marker into layer pictures; it would appear twice.
- Not yet visible with the saved mapping: a stray surface covers it (see Calibration state).

### Layer 2: Water & Glaciers (delivered to the stick 2026-11-11 17:11; install per CLAUDE.md item 20)

- Picture `2_water.png` (1280 x 720), regenerated 2026-11-11 17:25 in the cloud session from the CartTerra DEM, with no text (the 2026-11-09 draft had labels). Generator: `make_water_layer.py`, kept in the backup zip under `cloud-session-scripts/`.
- Numbers from this run: Barker drainage area 98.0 km2 (outflow cell DEM row 206, col 274); at the USGS gauge 95.0 km2 vs 93.8 published; Barker surface 0.57 km2. Mercator cell areas are scaled by cos2(39.99 deg) = 0.587 to ground area.
- Colours: streams feeding Barker #00d7ff; Barker watershed fill #00263a with a pale outline; other streams #285faa; lakes #0096ff; glacier dots #ebfaff with a dotted meltwater path. Map key entry "2" in `legends.json` uses these.
- Drainage network: D8 flow routing on the CartTerra DEM (priority-flood pit fill). Channels drawn above 0.6 km2 drainage inside the Barker watershed and above 2.5 km2 outside.
- Check: computed drainage at USGS gage 06725500 (Middle Boulder Cr at Nederland, 39.9617, -105.5042) = 95.1 km2 (draft) / 95.0 km2 (2026-11-11) vs USGS published 36.2 mi2 (93.8 km2).
- Barker watershed (2026-11-09 draft): everything draining to the reservoir outflow cell (DEM row 205, col 281) = 100.5 km2; the 2026-11-11 run picked the outflow cell at row 206, col 274 and got 98.0 km2.
- Lakes: hydro-flattened (perfectly level) surfaces in the DEM. Barker shows as 0.63 km2 (published full-pool area 1.70 km2; the DEM captures the water level at survey time and the 94 m grid trims the shoreline).
- Glaciers: USGS GNIS points (no outlines): Arapaho 40.02328, -105.64780; Isabelle 40.06328, -105.64498; Navajo 40.05583, -105.64639; Arikaree 40.05000, -105.64167; Fair 40.06008, -105.65716 (west of the Divide). Peck Glacier omitted (no verified coordinates yet).
- Finding: none of these glaciers drain to Barker. Arapaho and Arikaree feed North Boulder Creek (Boulder's Silver Lake / Green Lakes supply); Isabelle and Navajo feed South St. Vrain Creek; Fair drains west of the Divide. Barker is fed by snowmelt in the Middle Boulder Creek headwaters.
- Possible upgrade: GLIMS glacier outlines and NHD flowlines, if downloaded.

### Layer 1: Foliage (on the Pi since 2026-11-11)

- Source: LANDFIRE 2025 Existing Vegetation Type (layer LF2025_EVT), 30 m, requested from the LANDFIRE Product Service API (https://lfps.usgs.gov/api/job/submit, needs Email, Layer_List, Area_of_Interest) for the box -105.73 39.87 -105.43 40.11. Job 43fe1a5f-9a87-4290-9784-0d5f48855054, submitted with the user's email at their request. Class names come from the .vat.dbf table in the download.
- Processing: reprojected from the job's local Albers projection to the footprint in EPSG:3857 (most-common-value resampling), then the 59 classes present were grouped into 13 display classes.
- Display classes, colour (R,G,B), share of the map, EVT codes:
  - Spruce-fir forest (0,110,70) 26.6%: 7055, 7056
  - Lodgepole pine (40,170,60) 26.2%: 7050
  - Ponderosa pine (170,200,40) 8.1%: 7054, 7117
  - Mixed conifer / Douglas-fir (0,160,150) 4.5%: 7051, 7052, 7061
  - Limber & bristlecone pine (170,90,220) 0.7%: 7057
  - Aspen (255,200,0) 3.2%: 7011
  - Shrubland (220,120,40) 1.5%: 7107, 7126, 7086, 7127, 7153, 9328, 9336
  - Meadow & grassland (150,255,120) 1.5%: 7146, 7145, 9828, 9309
  - Streamside willow & wetland (0,220,255) 1.9%: 9022, 9019, 9021, 9519, 9017, 9329, 9011, 9829
  - Alpine tundra (230,150,170) 3.3%: 7144, 7070, 7143
  - Bare rock & scree (120,120,125) 8.7%: 9016, 9018, 9001, 9024
  - Snow & ice (255,255,255) 10.2%: 7735
  - Open water (30,70,255) 0.7%: 7292
  - Dark (no light) 2.8%: roads, developed and agricultural classes (72xx except 7292, 79xx)
- Caveat: LANDFIRE's "Glacier and Ice Field" class covers about 10% of the map, far more than the real glaciers (see Layer 2). It is mostly seasonal and perennial snowfields on high ground. The legend says "Snow & ice".
- Alignment check: Barker Reservoir and the Nederland town footprint land where the spec's reference positions predict.

### Layer 3: Wildlife (on the Pi since 2026-11-11)

- Source: Colorado Parks and Wildlife Species Activity Mapping, service https://services5.arcgis.com/ttNGmDvKQA7oeDQ3/arcgis/rest/services/CPWSpeciesData/FeatureServer, queried by the footprint envelope in EPSG:3857 on 2026-11-10. Layer ids: bighorn 8-18, black bear 19-22, elk 33-44, moose 80-85, mule deer 96-106.
- What exists inside the footprint (share of map area):
  - Elk: overall range 100%, summer range 87%, summer concentration 42%, winter range 39%, winter concentration 17%, severe winter range 13.5%, production (calving) 12%, migration corridors 22%, highway crossings, 9 migration-pattern lines. No limited-use or resident-population areas.
  - Moose: overall and summer range 100%, winter range 29%, concentration areas 20%, priority habitat 12%, 3 migration-pattern lines.
  - Mule deer: overall and summer range 100%, winter range 30%, winter concentration 0.4%, 1 migration-pattern line. Nothing else.
  - Black bear: overall range 100%, human conflict area 29%, summer concentration 22%, fall concentration 0.9%.
  - Bighorn sheep: overall range only, 0.8% of the map, at the south edge near the southwest corner. No seasonal ranges mapped here.
- Frames and their mapper layer numbers on the Pi:
  - 3 (overview, 3_wildlife.png): one hatch direction and colour per species: elk winter range (amber, vertical), mule deer winter range (green, horizontal), moose concentration areas (magenta, diagonal), black bear summer concentration (red, opposite diagonal), bighorn range (solid light blue).
  - 6 elk, 7 moose, 8 mule deer, 9 black bear, 10 bighorn: one frame per species with every range type above. Shared colours: summer green, winter blue, winter concentration cyan, severe winter white hatch, calving magenta hatch, migration yellow, highway crossings red, bear conflict orange hatch, bear fall concentration amber, moose priority habitat teal.
  - Ranges that cover 100% of the map are not filled; the legend notes say so in words.
- Migration-pattern lines are drawn without arrowheads: the data does not state which way the animals travel along them. The touchscreen text was rewritten on 2026-11-11 and no longer mentions arrows.
- Touchscreen: the first page of Animal Migration has buttons All / Elk / Moose / Mule deer / Black bear / Bighorn, which project layers 3, 6, 7, 8, 9, 10.

### Layer 4: Infrastructure (generated on the Pi, 2026-11-11, at the user's request)

- Made by `scripts/make_infrastructure_map.py` on the Pi (PIL only, 3x supersampled, drawn on black at 1280 x 720 using the footprint above). Output: `~/Desktop/Nederland Layer Images/4 Nederland Infrastructure/4_infrastructure.png`.
- Source: OpenStreetMap via the Overpass API, cached on the Pi in `map-data/osm_infrastructure.json` and `osm_buildings.json`. Run the script with `--fetch` to redraw from fresh data. Licence ODbL; the credit "OpenStreetMap contributors" is on the map key page.
- What is drawn (colours as in `legends.json` entry "4"; keep the two in sync):
  - State highway (255,210,30); other roads white; dirt and 4WD roads (205,130,60); driveways grey (150,150,150)
  - Railroad (255,60,200), dashed inside the Moffat Tunnel
  - Power lines, substations, towers (120,255,80)
  - Ski lifts (185,140,255)
  - Reservoirs (45,110,255); dams, water pipelines, wastewater plant (60,205,255)
  - Buildings: one dot each (255,170,90), 4,654 of them
  - Fire stations: red dots (255,45,45); schools, library, town hall, post office: white squares
- Check done here on the picture from the backup: Barker Reservoir and the town sit where the footprint predicts (about pixel 1030, 440 and 950, 450), and highways 119 and 72 meet at the town.
- Not yet seen on the real model.

### Layer 5: Live temperature

- `scripts/live_temperature.py` on the Pi, a port of the user's p5.js sketch (`Code.txt`). Synoptic Data `stations/latest`, air temperature, last 60 minutes; inverse-distance weighting (power 2); 1°F bands, blue 32°F to yellow 66°F to red 100°F; refreshed every 10 minutes.
- Area: since 2026-11-11 it covers the model's footprint (it was a 10-mile square around 39.982, -105.509, which misplaced stations on a model about 15 miles across). The API query is a circle of 11.1 miles around the footprint centre, clipped to the box.
- Real fetch on the Pi, 2026-11-11 13:43: 19 stations, 46 to 71°F. One station read 71°F beside stations near 50°F; there is no outlier filter.
- The Synoptic API key is in `~/.config/nederland/synoptic_key` on the Pi and is not in the backups. It is still in plain text in `Code.txt` on the USB stick.

## Pi software state (as of the 14:07 backup, 2026-11-11)

The update package nederland_pi_update_2026-11-11.zip prepared here was installed, compiled and tested on the Pi the same day. Replaced files are kept on the Pi in `update-backups/2026-11-11_134325/`. The Pi's Claude then added more. In place now:

- Projector app (C++, openFrameworks): layers 0 to 10, two-digit folder numbers, the "You are here" marker. Binary rebuilt 14:04. The project copy and the built copy of the sources are identical.
- Touchscreen controller: "Map key" page first on layers 1, 3 and 4; animal buttons on layer 3; English and Spanish throughout.
- Real page text replaced all placeholder text (English and Spanish). Layers 1, 2, 4, 5 have 4 pages, layer 3 has 5, plus the key page. User's style rule for this text: plain short declarative sentences, no "what this means" framing, no "it's not this, it's this" contrasts.
- Live temperature on the model footprint; infrastructure picture and its generator script.
- User instruction to the Pi's Claude: stop the projection (`scripts/stop_all.sh`) when a piece of work ends, because the full-screen menu blocks the desktop.

What was tested on the Pi: a scripted tour of the real controller code against the running mapper (each button sent the right layer and the HDMI output changed to that picture). What was NOT tested: the projector on the physical model (it was not connected) and real finger taps.

### Calibration state (not finished)

The saved mapping `ofxpimapper.xml` holds two surfaces:

- The "Nederland Layers" quad with corners (16, -19), (1296, -19), (1296, 701), (443, 684). It runs off the top and right of the 1280 x 720 projector and its bottom-left corner is pulled far in, so it is not yet fitted to the model's four base corners.
- A hexagon surface with no source, centred at (1168, 735), which shows as a checkerboard over the bottom-right of the picture and hides the "You are here" marker. Probably a calibration experiment. To remove it: mode 3, select it, Backspace or Delete, then `s`.

### Open items

- Calibrate the quad to the model's base corners and delete the hexagon surface.
- Water layer: picture and map key on the stick, not yet installed (CLAUDE.md item 20); page text to be revised to match the picture.
- Facts in the touchscreen text were written by the Pi's Claude from general knowledge and not checked against sources. To verify before the exhibit opens: Nederland's water source (Middle Boulder Creek above the reservoir); Barker Dam 1910, 175 ft; Cold Springs Fire July 2016, 528 acres, 8 homes, about 2,000 evacuated; town population about 1,500; Highway 119 is 17 miles to Boulder; Peak to Peak byway 1918; Moffat Tunnel 6.2 mi, 1928; moose released 1978-79 (about 24); elk nearly gone by 1910; treeline about 11,400 ft; model low point about 7,000 ft; North Arapaho Peak 13,502 ft. The model low point conflicts with this spec: the DEM minimum is 2,257 m, which is about 7,400 ft.
- Spanish text and Spanish legend labels are draft translations and need a native-speaker review.
- Live temperature: the stamp and station numbers are still drawn on the model; no outlier filter.
- System tuning script (updates, watchdog, Wi-Fi power saving) written but not run; a real reboot test is still outstanding; the Pi has no fan (66 to 70 °C under load).

## History

- v1 footprint (uploaded to CartTerra): 24 km UTM zone 13N square, W 438500, E 462500, S 4414800, N 4438800. CartTerra expanded it to the north-aligned box above.
- v2 footprint (north-aligned Mercator square, -105.72 to -105.44, 39.882654 to 40.097178) was prepared but not used.
- 2026-11-11: update package nederland_pi_update_2026-11-11.zip (built from the Pi's backup of 2026-11-02 17:02) installed on the Pi at 13:43; marker, real page text and the infrastructure layer added on the Pi by 14:07.

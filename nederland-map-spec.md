# Nederland map spec

This is the master spec for the printed terrain model and every projected layer: the model's footprint, the lat/lon to
pixel formula and the source of each layer picture. Every layer must be rendered to exactly this footprint. The spec
lives in the project "Projection Mapping Software" (the cloud session that makes the layer pictures) as
`nederland-map-spec.md`. The Pi keeps a copy at `~/nederland-projection/MAP_SPEC.md`; when the two differ, this
file wins. For software on the Pi, the detailed record is the Pi's `NOTES.md`, stored here in two parts as
`pi/NOTES-part1.md` and `pi/NOTES-part2.md`.

Last synced with the Pi: 2026-11-11 23:40, backup `NederlandProjection_2026-11-11_2339.zip` (V2 plus the three changes
of hand-off entry 9). Pi state described in this file is as of that backup. Hand-off file: `pi/FOR_CLOUD_SESSION.md`.
Since then (updated 2026-12-23): changes reach the Pi from GitHub `main`, the mapper has 34 views (0 to 33), and since 2026-11-20 the
projection is rotated 90 degrees counterclockwise in the saved mapping. Pictures stay north-up. The current record is
`nederland-projection/NOTES.md`.

Still binding and unchanged by V2: the footprint, the lat/lon to pixel formula, 1280 x 720, black = no light, no text on
projected pictures, the marker at (944, 417) drawn by the mapper and never baked into a picture.

Status: LOCKED to the CartTerra export of 2026-11-10 (session d63793eb-7925-46b1-a876-50488301ede7). The extent below is read from that export's DEM GeoTIFF, so it describes what was actually printed.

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
- Print mesh: nederland_24in_3in-tall.stl, Z rescaled in the cloud session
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
- Black = no light. No text on projected pictures.
- In ofxPiMapper, calibrate one quad to the model's four base corners; all layers share it.
- Optional refinement: pre-warp layers using the DEM and the projector's position to cancel sideways shift on tall terrain. Model Z for this = 7.1 mm + (elevation - 2256.9 m) * 0.03733 mm/m.
- Scripts on the Pi that draw their own pictures (`live_temperature.py`, `make_infrastructure_map.py`) carry the footprint as `MODEL_W/E/S/N` in lat/lon and use the same Web Mercator mapping straight to 1280 x 720. If the footprint ever changes, change it in both.

### Where pictures go on the Pi

- Desktop folder `~/Desktop/Nederland Layer Images/`, one numbered sub-folder per mapper view (one or two digits); file names are free, the newest picture in a folder wins, hot-reloaded within seconds; `STATUS.txt` there reports what each view uses.
- The mapper (`LayerSource.cpp`) has 34 views, 0 to 33: pictures 0 to 30 (5 is the live temperature) and the animated weather views 31 to 33.

| View | Folder / picture on the Pi | Made by | Shown on a slide |
|---:|---|---|---|
| 0 | none (plain white; optional `0 Home Screen`) | | home screen |
| 1 | `1 Foliage by Elevation/1_foliage.png` | cloud session (LANDFIRE) | Foliage, first slide and "All the colors" |
| 2 | `2 Water and Glaciers/2_water.png` | cloud session (DEM) | Water, last slide |
| 3 | `3 Animal Migration/3_wildlife.png` | cloud session (CPW) | no |
| 4 | `4 Nederland Infrastructure/4_infrastructure.png` | Pi, OpenStreetMap | no |
| 5 | `bin/data/layers/5_live_temperature.png` (no Desktop folder; a `5 ...` folder would override it) | Pi, every 10 min | Temperature, both slides |
| 6 | `6 Wildlife - Elk/3_wildlife_elk.png` | cloud session (CPW) | no (input for 14 to 16) |
| 7 | `7 Wildlife - Moose/3_wildlife_moose.png` | cloud session (CPW) | Animals, moose |
| 8 | `8 Wildlife - Mule Deer/3_wildlife_mule_deer.png` | cloud session (CPW) | Animals, mule deer |
| 9 | `9 Wildlife - Black Bear/3_wildlife_black_bear.png` | cloud session (CPW) | Animals, black bear |
| 10 | `10 Wildlife - Bighorn Sheep/3_wildlife_bighorn.png` | cloud session (CPW) | no |
| 11 | `11 Water - Glaciers/11_water_glaciers.png` | Pi, derived from 2 | Water, glaciers only |
| 12 | `12 Water - Glacier Meltwater/12_water_glacier_meltwater.png` | Pi, derived from 2 | Water, meltwater paths |
| 13 | `13 Water - Barker Reservoir/13_water_barker_reservoir.png` | Pi, derived from 2 | Water, land that fills Barker |
| 14 | `14 Elk - Summer/14_elk_summer.png` | Pi, derived from 6 | Animals, elk in summer |
| 15 | `15 Elk - Winter/15_elk_winter.png` | Pi, derived from 6 | Animals, elk in winter |
| 16 | `16 Elk - Routes and Crossings/16_elk_routes_and_crossings.png` | Pi, derived from 6 | Animals, routes and road crossings |
| 17 | `17 Infrastructure - Roads/17_infrastructure_roads.png` | Pi, OpenStreetMap | Infrastructure, roads |
| 18 | `18 Infrastructure - Homes and Fire/18_infrastructure_homes.png` | Pi, OpenStreetMap | Infrastructure, homes and fire stations |
| 19 | `19 Infrastructure - Water and Power/19_infrastructure_water_power.png` | Pi, OpenStreetMap | Infrastructure, water and power |
| 20 | `20 Infrastructure - Railroad/20_infrastructure_rail.png` | Pi, OpenStreetMap | Infrastructure, railroad |
| 21 | `21 Foliage - Around Town/21_foliage_around_town.png` | Pi, derived from 1 | Foliage, around town |
| 22 | `22 Foliage - High Forest/22_foliage_high_forest.png` | Pi, derived from 1 | Foliage, high forest |
| 23 | `23 Foliage - Above the Trees/23_foliage_above_the_trees.png` | Pi, derived from 1 | Foliage, above the trees |
| 24 | `24 Glacier - 1900/24_glacier_1900.png` | cloud session, `make_glacier_timeline.py` | Water, glacier timeline (1900) |
| 25 | `25 Glacier - 1960/25_glacier_1960.png` | cloud session | Water, glacier timeline (1960) |
| 26 | `26 Glacier - 1973/26_glacier_1973.png` | cloud session | Water, glacier timeline (1973) |
| 27 | `27 Glacier - 1999/27_glacier_1999.png` | cloud session | Water, glacier timeline (1999) and the three slides after it |
| 28 | `28 Mountains - Peaks/28_mountains_peaks.png` | cloud session, `make_ski_landmarks.py` (OSM peaks on LANDFIRE rock, tundra and snow from picture 1) | Mountains, the Indian Peaks |
| 29 | `29 Mountains - Eldora/29_mountains_eldora.png` | cloud session (OSM) | Mountains, Eldora ski area |
| 30 | `30 Mountains - Divide/30_mountains_divide.png` | cloud session (OSM) | Mountains, the Continental Divide |

Since 2026-12-02 view 0 has a picture: `0 Home Screen/0_home.png` (white, approximate 500 ft contours drawn from OSM
spot heights with their labels, Eldora's runs, the Divide dashed, 11 named
landmarks; the only projected picture with words, by the user's decision of 2026-12-02). Views 13 and 24-27 also carry
OSM features (runs on 13, North and South Arapaho Peak on 24-27), drawn by `make_story_pictures.py` and
`make_glacier_timeline.py` through `make_ski_landmarks.py`.

### Slides and the view each one projects (V2)

| Topic | Views in slide order |
|---|---|
| Foliage | 1 → 21 around town → 22 high forest → 23 above the trees → 1 with the full key |
| Water | 11 glaciers only → 24-27 glacier timeline (animated, see below) → 27 thinner → 27 the 2026 melt → 27 the last corner → 12 glacier meltwater → 13 land that fills Barker → 2 all creeks |
| Animals | 14 elk summer → 15 elk winter → 16 elk routes and crossings → 7 moose → 8 mule deer → 9 black bear |
| Infrastructure | 17 roads → 18 homes and fire stations → 19 water and power → 20 railroad |
| Temperature | 5 → 5 |
| Mountains (2026-12-02) | 28 peaks → 29 Eldora → 30 Continental Divide |

Each topic ends with a Sources slide that keeps the last picture. Bighorn sheep (10) and the all-animals overview (3) have no slide; the user can ask for them back.

### Slide pictures 11 to 23: how the Pi makes them, and what the cloud session could replace

- The Pi has no GIS data. `scripts/make_story_pictures.py [water] [elk] [foliage]` derives 11 to 16 and 21 to 23 from pictures 2, 6 and 1 **by colour**; `scripts/make_infrastructure_map.py --all` draws 4 and 17 to 20 from the cached OpenStreetMap data. If a full picture is replaced, both scripts must be run again on the Pi.
- Known limits of the derived pictures: elk summer (14) shows only summer range that is not also winter range (in picture 6 the winter range is drawn on top); one small black speck in elk winter (15); the Barker mask in 13 is colour-based.
- Cleaner pictures rendered here from the source data would be welcome (not urgent). Same footprint, 1280 x 720, black background, no text, no marker:
  - 14 Elk summer: summer range including where it overlaps winter range. Summer range (30,105,45), concentration areas (60,190,80), calving areas as stripes (255,80,195).
  - 15 Elk winter: winter range (40,90,225), concentration and severe winter range (80,210,255).
  - 16 Elk routes and crossings: both ranges very dim (14,50,22) and (16,36,92), migration routes (255,225,0), highway crossings (255,45,45).
  - 11 / 12 / 13 Water: 11 = the five glaciers alone; 12 = glaciers and their meltwater paths bright, other creeks dim, no Barker fill; 13 = only the Barker drainage area, its streams and the reservoir. Colours as in `2_water.png`.
  - 21 to 23 (foliage with one life zone lit, the rest at 16%) are fine as derived.
- If a colour changes, say so: the slide keys in `controller/exhibit_content.py` must match.
- Delivery: put the PNG on the stick and say which view number it is for. The Pi session copies it into the folder whose name starts with that number and takes that view out of `make_story_pictures.py` (otherwise the script's newer file would win).

### Glacier timeline: views 24 to 27 (made in the cloud session 2026-11-23, on the Pi since 2026-11-30)

- User request 2026-11-23: animate the glacier projection to show how the glaciers have shrunk over time, with touchscreen pages to match.
- Data: Arapaho Glacier is the one glacier on the model with a measured area series: 1900 0.34 km2, 1960 0.25, 1973 about 0.23, 1999 0.16 (Haugen et al. 2010; details and sources in `controller/glacier_record.py` and `SOURCES.md`). Only measured years are shown; nothing is interpolated between them.
- Picture per year (`scripts/make_glacier_timeline.py`, PIL): black; a filled disc (235,250,255) of exactly the measured area at the model's scale, centred on the GNIS point (40.02328, -105.64780 = pixel 333.7, 249.6), drawn as an ellipse 1.78x wide so it is round on the model; from 1960 on a 2 px ring (120,180,210) at the 1900 size. Disc size in the 1280 x 720 picture: 1900 34.9 x 19.6 px, 1999 23.9 x 13.4 px (about 12.5 mm and 8.6 mm across on the 18 in print the user switched to on 2026-11-17; 16.6 mm and 11.4 mm on the 24 in mesh described above). The disc shows the area, not the outline: no glacier outlines for these years are on hand. GLIMS outlines would be the upgrade.
- Animation: no change to the mapper beyond four more views. The touchscreen widget `controller/glacier_timeline.py` moves a play head along 1900 to 1999 at 15 years a second and sends `/layer 24..27` as it reaches each measured year; the mapper's cross-dissolve (0.8 s) blends one disc into the next. Loops: 1.5 s on 1900, 3.5 s on 1999.
- The other four glaciers are not drawn on these views (no area series for them in the sources used).

### Legends and text: NOT on the projection (decided by user, 2026-11-10)

- Projected frames carry map colour only: no legend, title, source credit, numbers or time stamp. Since V2 this holds for every view including live temperature (stations are ringed dots; the readings are on the touchscreen).
- Map keys are per slide: the `key` list of each slide in `controller/exhibit_content.py` (`K(color, en, es, style, angle)`; styles solid, line, dash, hatch, outline, outline_fill, dot). The full foliage key is the slide "All the colors". V1's `controller/legends.json` and its "Map key" page are gone.
- Never write "what the colors mean" (the user dislikes the phrase).
- **Rule for all visitor text (user, 2026-11-11), which applies to anything written here for the slides too:** plain short statements, about 35 words and one idea per slide, every fact from a source listed in `SOURCES.md`. No "it's not this, it's this" contrasts, and no headings or labels built like "where this comes from", "what this does", "what this means". Say the thing itself. The wording in `exhibit_content.py` (stored here as `pi/exhibit_content.py`) is the reference; older copies of the slide text are void.
- Sources slide: one-line citations (what the information is, who published it), then one line "Official websites" with each name and short address. No long links on screen; exact pages are in `SOURCES.md`. In `exhibit_content.py`, `"sources"` is `{"from": [...], "more": [...]}`.

### "You are here" marker (live on the Pi since 2026-11-11)

- Wild Bear Nature Center's new permanent building (after the Oct 9, 2025 Caribou Village fire destroyed the downtown interim center): Wild Bear's 5 acres on the SE corner of Mud Lake Open Space, north side of Indian Peaks Drive (CR 128) at Highway 72 (Peak to Peak). Address used by Wild Bear: 88 Indian Peaks Dr / 60 Indian Peaks Rd, Nederland.
- Exact coordinates (pin dropped by user, 2026-11-10): 39.972597, -105.512752
  - EPSG:3857: X = -11745625.80, Y = 4861961.02
  - fx = 0.7376, fy = 0.4204
  - On the model: 448.4 mm from the west edge, 256.4 mm from the south edge (17.65 in, 10.10 in). That is about 1.25 km north and 0.17 km west of the town-center reference.
  - Working canvas (2680 x 2688, origin top-left): pixel (1977, 1558). Pi 1280 x 720 frame: pixel (944, 417).
- Do not use 39.9598, -105.5094 (event-page metadata; that is downtown, the old site).
- How it is drawn: by the projector program, NOT baked into any picture. `LayerSource::drawMarker(float labelAlpha)`: a red dot with black and white rings at pixel (944, 417) on every view; the black plate reading "You are here / Usted está aquí" shows only on the white home screen and fades out inside a topic (since 2026-11-11 23:32). The marker is drawn squeezed by 1.783 so it is round on the model. Move or hide it with `export NEDERLAND_YOU_ARE_HERE="x,y"` (or `="off"`) in `scripts/start_mapper.sh`.
- Do not draw the marker into layer pictures; it would appear twice.

### Layer 2: Water & Glaciers (installed on the Pi 2026-11-11 17:23)

- Picture `2_water.png` (1280 x 720), regenerated 2026-11-11 17:25 in the cloud session from the CartTerra DEM, with no text (the 2026-11-09 draft had labels). Generator: `make_water_layer.py`, kept on the Pi and in the backup zip under `nederland-projection/cloud-session/` (reference only: it needs the DEM GeoTIFF, which is not on the Pi).
- Numbers from this run: Barker drainage area 98.0 km2 (outflow cell DEM row 206, col 274); at the USGS gauge 95.0 km2 vs 93.8 published; Barker surface 0.57 km2. Mercator cell areas are scaled by cos2(39.99 deg) = 0.587 to ground area.
- Colours: streams feeding Barker #00d7ff; Barker watershed fill #00263a with a pale outline; other streams #285faa; lakes #0096ff; glacier dots #ebfaff with a dotted meltwater path. The water slide keys in `exhibit_content.py` use these.
- Drainage network: D8 flow routing on the CartTerra DEM (priority-flood pit fill). Channels drawn above 0.6 km2 drainage inside the Barker watershed and above 2.5 km2 outside.
- Check: computed drainage at USGS gage 06725500 (Middle Boulder Cr at Nederland, 39.9617, -105.5042) = 95.1 km2 (draft) / 95.0 km2 (2026-11-11) vs USGS published 36.2 mi2 (93.8 km2).
- Barker watershed (2026-11-09 draft): everything draining to the reservoir outflow cell (DEM row 205, col 281) = 100.5 km2; the 2026-11-11 run picked the outflow cell at row 206, col 274 and got 98.0 km2.
- Lakes: hydro-flattened (perfectly level) surfaces in the DEM. Barker shows as 0.63 km2 (published full-pool area 1.70 km2; the DEM captures the water level at survey time and the 94 m grid trims the shoreline).
- Glaciers: USGS GNIS points (no outlines): Arapaho 40.02328, -105.64780; Isabelle 40.06328, -105.64498; Navajo 40.05583, -105.64639; Arikaree 40.05000, -105.64167; Fair 40.06008, -105.65716 (west of the Divide). Peck Glacier omitted (no verified coordinates yet).
- Finding: none of these glaciers drain to Barker. Arapaho and Arikaree feed North Boulder Creek (Boulder's Silver Lake / Green Lakes supply); Isabelle and Navajo feed South St. Vrain Creek; Fair drains west of the Divide. Barker is fed by snowmelt in the Middle Boulder Creek headwaters. The water slides follow this: they say Barker fills with melted snow, without a contrast sentence.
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
  - Ranges that cover 100% of the map are not filled.
- Migration-pattern lines are drawn without arrowheads: the data does not state which way the animals travel along them. The touchscreen text does not mention arrows.
- Touchscreen (V2): Animal Migration is a row of slides projecting 14, 15, 16 (elk, derived from picture 6), then 7, 8, 9. V1's animal buttons are gone; pictures 3, 6 and 10 are installed but no slide shows them.

### Layer 4: Infrastructure (generated on the Pi, 2026-11-11, at the user's request)

- Made by `scripts/make_infrastructure_map.py` on the Pi (PIL only, 3x supersampled, drawn on black at 1280 x 720 using the footprint above). Output: `~/Desktop/Nederland Layer Images/4 Nederland Infrastructure/4_infrastructure.png`.
- Source: OpenStreetMap via the Overpass API, cached on the Pi in `map-data/osm_infrastructure.json` and `osm_buildings.json`. Run the script with `--fetch` to redraw from fresh data. Licence ODbL; the credit "OpenStreetMap contributors" is on the Infrastructure Sources slide.
- Drawn features and colours (the slide keys in `exhibit_content.py` use these colours; keep the two in sync):
  - State highway (255,210,30); other roads white; dirt and 4WD roads (205,130,60); driveways grey (150,150,150)
  - Railroad (255,60,200), dashed inside the Moffat Tunnel
  - Power lines, substations, towers (120,255,80)
  - Ski lifts (185,140,255)
  - Reservoirs (45,110,255); dams, water pipelines, wastewater plant (60,205,255)
  - Buildings: one dot each (255,170,90), 4,654 of them
  - Fire stations: red dots (255,45,45); schools, library, town hall, post office: white squares
- Check done here on the picture from the backup: Barker Reservoir and the town sit where the footprint predicts (about pixel 1030, 440 and 950, 450), and highways 119 and 72 meet at the town.
- V2 slide views: `make_infrastructure_map.py --view roads|homes|water_power|rail` (or `--all`) writes 17 to 20, each with only that slide's features (`highway_dim` = highways in dim olive for orientation).
- Not yet reported how it looks on the real model.

### Layer 5: Live temperature

- **Moving to Open-Meteo (2026-11-30, user request):** the source becomes the Open-Meteo GFS endpoint (NOAA GFS + HRRR), current `temperature_2m` at an 8 x 8 grid of points spread evenly in Web Mercator over the footprint, one request, no API key, every 15 minutes; same as `p5/weather_open_meteo.js`. Fetch code: `nederland-projection/scripts/open_meteo.py`. Grid points replace stations, so there are no station dots. Free API terms: non-commercial, under 10,000 calls a day, credit Open-Meteo (CC BY 4.0). Pi steps: `FOR_PI_SESSION.md` section 5. The lines below describe the Synoptic version still running on the Pi until then.
- `scripts/live_temperature.py` on the Pi, a port of the user's p5.js sketch (`Code.txt`). Synoptic Data `stations/latest`, air temperature, last 60 minutes; inverse-distance weighting (power 2); 1°F bands, blue 32°F to yellow 66°F to red 100°F; refreshed every 10 minutes. Since V2 the picture has no numbers and no time stamp: each station is a ringed dot, and the readings are on the touchscreen.
- Area: since 2026-11-11 it covers the model's footprint (it was a 10-mile square around 39.982, -105.509, which misplaced stations on a model about 15 miles across). The API query is a circle of 11.1 miles around the footprint centre, clipped to the box.
- Real fetch on the Pi, 2026-11-11 13:43: 19 stations, 46 to 71°F. One station read 71°F beside stations near 50°F; there is no outlier filter.
- The Synoptic API key is in `~/.config/nederland/synoptic_key` on the Pi and is not in the backups. `Code.txt` on the stick and in this project (`pi/Code.txt`) has the key blanked.

## Pi software state (as of the 23:39 backup, 2026-11-11)

`nederland-projection/VERSION` says V2. Detail is in the Pi's `NOTES.md` (the "VERSION 2" section and the Running plan; stored here as `pi/NOTES-part1.md` and `pi/NOTES-part2.md`) and in `pi/HOW_IT_WORKS.md`.

- Releases: `NederlandProjection_V1.zip` (frozen 22:00, SHA-256 8d7db728...3adfd) and `NederlandProjection_V2.zip` (frozen 22:20, SHA-256 14b496b9...0ba4); both checksums were verified against the uploaded zips in this session. The current state is V2 plus three later changes (marker words, Sources slide, wording pass), found only in the dated backup `NederlandProjection_2026-11-11_2339.zip`.
- Touchscreen (V2): each topic is a story of slides, one idea and about 35 words each, 30 px text, a short colour key under the text, a Sources slide at the end; English and Spanish. Home top left, Español/English alone top right, Back / dots / Next along the bottom; Exit only with mouse and keyboard attached. A screen untouched for 3 minutes returns to the English menu (`IDLE_RESET_S = 180`).
- Files: all visitor text, keys and sources in `controller/exhibit_content.py`; the app in `controller/nederland_control.py`; `scripts/make_story_pictures.py`, `make_infrastructure_map.py`, `live_temperature.py`. Gone: `controller/legends.json`, and the page text (`LAYERS` with `pages`) inside the controller.
- Mapper: views 0 to 23; picture drawn through a mipmapped, anisotropic x4 texture (thin lines no longer break up); marker round on the model, words only on the home screen; idle 20 fps; `ofxOsc` no longer used. Projector stays at 1280 x 720 (forced CVT mode, kept on purpose).
- System: tuning script run by the user 2026-11-11 21:00 (watchdog 15 s, Wi-Fi power save off, background timers off); upgraded and rebooted, kernel 6.18.60; the exhibit started by itself after the reboot.
- User's verdict on V2 (23:27): likes it. Not yet reported: how it looks on the physical model, or with visitors.
- User instruction to the Pi session: stop the projection (`scripts/stop_all.sh`) when a piece of work ends, because the full-screen menu blocks the desktop.

Tested on the Pi: a scripted tour of the real controller code, every slide in EN and ES (all story slides fit at 30 px; temperature slides at 26 to 29; Sources at 18 to 21), views sent in the order of the slide table, and screen captures of the projector output. NOT tested: the projector on the physical model and real finger taps.

### Calibration state

Redone by the user 2026-11-11 20:32. The saved mapping holds one "Nederland Layers" quad with corners (350, 0), (1013, 24), (1024, 715), (315, 719): about 690 x 720 px on the projector. The source-less hexagon surface is gone. Whether the corners match the model's base corners is for the user to confirm on the model.

### Open items

For the cloud session (from the Pi's hand-off, in order of value; none urgent):

- Cleaner slide pictures for views 14, 15, 16 and 11, 12, 13 rendered from the source data (see "Slide pictures 11 to 23").
- A fact check of the slides against `SOURCES.md`. Several sources are Wikipedia or a single news article (Moffat Tunnel length and date, the 2001 purchase of Barker by the City of Boulder, the 175 ft dam). Flag anything in the animal or foliage slides that the CPW or LANDFIRE data contradicts. The NPS brochure gives 9,000 and 11,400 ft for the life-zone limits; the NPS web page says 11,000 ft.
- If the user wants bighorn sheep or the all-animals overview back: a two-sentence slide text with a source for each.

On the Pi side:

- The user has not yet said how V2 looks on the physical model, or tried it with visitors.
- Spanish is the Pi session's translation and needs a native speaker.
- Live temperature has no outlier filter (one station read 71°F beside stations near 50°F on 2026-11-11).
- Post-reboot checks (bootloader version, boot time) are still to do; the Pi has no fan (66 to 70 °C under load).
- Emailing the release zips is not possible from the Pi (no mail account); the user can attach them by hand.

Closed since the 14:07 backup: water layer installed; calibration redone and hexagon removed; numbers and stamp removed from the temperature picture; model low point corrected to about 7,400 ft; V1 facts with no checked source dropped from the slides (list at the end of `SOURCES.md`); system tuning run and reboot tested.

## History

- v1 footprint (uploaded to CartTerra): 24 km UTM zone 13N square, W 438500, E 462500, S 4414800, N 4438800. CartTerra expanded it to the north-aligned box above.
- v2 footprint (north-aligned Mercator square, -105.72 to -105.44, 39.882654 to 40.097178) was prepared but not used.
- 2026-11-11 13:43: update package nederland_pi_update_2026-11-11.zip (built from the Pi's backup of 2026-11-02 17:02) installed on the Pi; marker, real page text and the infrastructure layer added on the Pi by 14:07.
- 2026-11-11 17:23: water layer `2_water.png` installed on the Pi. 20:27: the stick was emptied of old zips at the user's request.
- 2026-11-11 22:00: software V1 frozen. 22:20: software V2 (slides, a picture per slide, views 11 to 23, sources). 23:30 to 23:40: marker words only on the home screen, short Sources slide, wording pass.
- 2026-11-11 23:42: this spec synced to the 23:39 backup; the Pi's NOTES.md, HOW_IT_WORKS.md, SOURCES.md, FOR_CLOUD_SESSION.md, Code.txt, release READMEs, `exhibit_content.py` and `make_story_pictures.py` stored in the project under `pi/`.
- 2026-11-23: glacier timeline (views 24 to 27, `controller/glacier_timeline.py`, four new Water slides) made in the cloud session; Pi steps in `nederland-projection/FOR_PI_SESSION.md` (project doc `glacier-timeline/FOR_PI_SESSION.md`).
- 2026-11-24: wording pass on this spec in the cloud session (intro merged, duplicate notes removed); no fact changed.

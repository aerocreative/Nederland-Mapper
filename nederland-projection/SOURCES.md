# Sources for the touchscreen text (V2, 2026-11-11; fact-checked 2026-12-05)

**What visitors see (changed 2026-11-11 23:45, user request):** the Sources slide at the end of each topic has two short
lists and no long links. First come one-line citations (what the information is, who
published it). Then "Official websites" names official government sites with a short address: nps.gov/romo, fs.usda.gov/arp,
landfire.gov, usgs.gov, bouldercolorado.gov, bouldercounty.gov, cpw.state.co.us, codot.gov, weather.gov/bou (all checked
to exist 2026-11-11). The exact pages behind each statement stay in the table below, for staff.

Every fact on a slide comes from one of these. The slides never name a source; each topic ends with a
"Sources" slide that lists them by name (`"sources"` in `controller/exhibit_content.py`). The web addresses
are kept here. Looked up on 2026-11-11 with web searches from the Pi session; the pages themselves were
not all read in full, so a local expert should still read the slides once before the exhibit opens.

## Foliage by Elevation
| Statement on the slides | Source |
|---|---|
| The plant map (13 kinds of cover) | LANDFIRE Existing Vegetation Type, USGS / USFS: https://landfire.gov |
| Montane forest (ponderosa on sunny slopes, Douglas-fir on shady ones, lodgepole, aspen) to about 9,000 ft; spruce and fir above | NPS Rocky Mountain NP brochure 2022: https://www.nps.gov/romo/planyourvisit/upload/ROMO_UnigridBrochure_2022.pdf ; CU Mountain Research Station: https://www.colorado.edu/mrs/visit/flora-fauna-funga (lodgepole and aspen also grow above 9,000 ft near Nederland, so the slide no longer says they stop there) |
| The forest ends around 11,000 ft (changed from 11,400 on 2026-12-05) | Hansen-Bristow & Ives 1985, Indian Peaks treeline study (mean treeline 3,365 m = 11,040 ft): https://www.erdkunde.uni-bonn.de/article/download/2081/2070/2084 ; NPS web page (tundra above 11,000 ft): https://www.nps.gov/romo/learn/nature/naturalfeaturesandecosystems.htm . 11,400 ft is the park brochure figure |
| LANDFIRE is led by the USDA Forest Service and the Department of the Interior; USGS EROS makes the data | https://landfire.gov/about.php |
| Treeline, tree growth at the top of the forest | USGS, Ecology of Rocky Mountain National Park: https://www.usgs.gov/geology-and-ecology-of-national-parks/ecology-rocky-mountain-national-park |

## Water & Glaciers
| Statement | Source |
|---|---|
| Arapaho "has long been called" Colorado's largest glacier (changed 2026-12-05: no source from the 2020s repeats the claim; the newest is Portland State's glacier site, 2011) and lies in Boulder's watershed | "Twentieth-century Changes in the Thickness and Extent of Arapaho Glacier", Arctic, Antarctic, and Alpine Research 42(2), 2010: https://bioone.org/journals/arctic-antarctic-and-alpine-research/volume-42/issue-2/1938-4246-42.2.198/ ; https://en.wikipedia.org/wiki/Arapaho_Glacier |
| Arikaree Glacier is the source of North Boulder Creek; Arapaho and Arikaree meltwater feeds the city's watershed | University of Colorado Mountain Research Station, field areas: https://www.colorado.edu/mrs/research/field-areas |
| Small glaciers sit just below the Divide; the dots show five (a sixth named one, Peck Glacier, west of the Divide, is inside the model but not drawn) | USGS GNIS names (fact check 2026-12-05) |
| Barker Dam completed in 1910; Barker is one of Boulder's main drinking-water sources; it spills with snowmelt in late spring | City of Boulder: https://bouldercolorado.gov/services/water-supply-and-planning ; https://bouldercolorado.gov/news/barker-dams-annual-spill-expected-coming-days-1 ; *Boulder's Waterworks* (2014): https://bouldercolorado.gov/media/5122/download . The old "up to 40 percent" came from BASIN (bcn.boulder.co.us), not the city, and was dropped on 2026-12-05 |
| Glacier positions; which creek each glacier drains to; the land that drains to Barker | USGS GNIS points and the model's own elevation data (cloud session, see MAP_SPEC.md) |
| Glacier timeline (added 2026-11-23): old maps and photos give Arapaho's size back to 1900 (on-ice measurements start about 1960); 0.34 km2 in 1900 (84 acres), 0.25 in 1960 (62), about 0.23 in 1973 (57), 0.16 in 1999 (40) | Haugen, Scambos, Pfeffer, Anderson 2010 (the paper above): 1900 and 1960 from Waldrop's 1964 plane-table map, 1973 from Johnson 1979, 1999 from a USGS aerial photograph of 13 Sep 1999. Numbers kept in `controller/glacier_record.py`; acres = km2 x 247.1, rounded |
| Thinning about 2.5 ft a year 1900-1960 (0.76 m), about 4 in a year 1960-2005 (0.10 m); thickest ice about 50 ft (about 15 m) | Haugen et al. 2010, abstract |
| The ice left sits in a shaded corner of its cirque, fed by avalanches, which slows its retreat; "may disappear in as few as 65 years" if recent trends continue | Haugen et al. 2010, abstract; Colorado State University glaciologist Dan McGrath in the Denver Gazette, 28 Sep 2025: https://www.denvergazette.com/2025/09/28/the-legacy-and-loss-of-colorados-once-mighty-glaciers/ |
| In 2026 Colorado had its worst snowpack on record, then record summer heat; Arapaho thinned nearly 10 ft (3 m); the glaciers measured (Isabelle, Arapaho, Andrews) doubled their rate of the five years before | Associated Press (Peterson and McDermott), 27 Oct 2026, quoting Dan McGrath, Colorado State University: https://abcnews.com/US/wireStory/colorados-glaciers-thinned-dramatically-due-record-low-snow-137601440 ; copies: https://www.ctvnews.ca/climate-and-environment/article/colorados-glaciers-thinned-dramatically-due-to-record-low-snow-and-heat-in-2026/ (same story: https://www.hotsr.com/news/2026/nov/01/colorados-glaciers-thinned-dramatically-due-to/) |
| On the model, the timeline disc has the measured area at the model's scale, centred on the GNIS point; it is a circle, not the glacier's outline | `scripts/make_glacier_timeline.py` (cloud session) |

| Eldora's ski runs on the Barker slide sit on land that drains to Barker (added 2026-12-02) | Runs: OpenStreetMap contributors (`map-data/osm_ski_landmarks.json`, downloaded 2026-12-02). The land: the model's own elevation data, as above. About 86 % of the run lines fall inside it; the picture shows only those parts |

## Animal Migration
| Statement | Source |
|---|---|
| Ranges, gathering areas, routes, highway crossings on the model | Colorado Parks and Wildlife, Species Activity Mapping (see MAP_SPEC.md) |
| More than 300,000 elk (CPW estimates: 308,610 after the 2024 hunt, 339,370 after 2025), the largest population in the world | CPW: https://cpw.state.co.us/species/elk ; 2026 Big Game License Recommendation Summary: https://cpw.state.co.us/sites/default/files/dam/aqvee0xw7w/2026-big-game-license-recommendation-summary-pwc-mailing-040926.pdf |
| Elk calves are born from late May into June | NPS, Rocky Mountain National Park, Elk: https://www.nps.gov/romo/learn/nature/elk.htm |
| Wildlife crossings and fences cut collisions by about 90 percent (State Highway 9; 92 % fewer crashes, 90 % fewer carcasses) | CDOT-2021-01 final report, Nov 2015 to Apr 2020: https://cpw.state.co.us/Documents/Conservation-Resources/SH9-Wildlife-Monitoring-Report.pdf |
| 24 moose released in North Park in 1978 and 1979 (12 each year, NPS); more than 3,000 today (CPW 2025 estimate 3,410); willows 91 % of the diet | CPW: https://cpw.state.co.us/moose-country ; NPS: https://www.nps.gov/articles/moose-research-in-rocky-mountain-national-park.htm |
| Mule deer feed on shrubs; some walk 40 miles or more between ranges (North Park mean 40.3 mi, longest 76.9 mi; changed from "60 miles" on 2026-12-05) | USGS SIR 2026-5123: https://pubs.usgs.gov/sir/2026/5123/sir20265123.pdf |
| A black bear tries to eat about 20,000 calories a day in fall | CPW news release, 5 Sep 2025: https://cpw.state.co.us/news/09052025/colorado-parks-and-wildlife-reminds-coloradans-lock-trash-and-food-sources-bear |
| Orange stripes: CPW "Black Bear Human Conflict Area" (two or more confirmed complaints a season) | CPW SAM map service: https://codex.cnhp.colostate.edu/arcgis/rest/services/CO_Public/CPW_sam/MapServer |

## Nederland Infrastructure
| Statement | Source |
|---|---|
| Roads, buildings, power lines, railroad, dams on the model | OpenStreetMap contributors (ODbL): https://www.openstreetmap.org/copyright |
| Peak to Peak dates to 1918, Colorado's oldest scenic byway, Black Hawk to Estes Park | CDOT: https://codot.gov/travel/colorado-byways/north-central/peak-to-peak ; USFS: https://www.fs.usda.gov/r02/arp/recreation/peak-peak-scenic-and-historic-byway |
| Cold Springs Fire, July 2016: 528 acres, eight homes | Boulder Office of Disaster Management: https://boulderodm.gov/latest-updates-for-cold-springs-fire/ ; Boulder County case study (eight homes, seven outbuildings) |
| Barker Dam is 175 feet tall, built for hydroelectric power, finished 1910 | Boulder Reporting Lab, 7 Apr 2026: https://boulderreportinglab.org/2026/04/07/wildfire-project-reveals-hidden-history-of-boulders-100-year-old-hydroelectric-system/ (the 175 ft figure comes from this one article) |
| The City of Boulder bought the dam in 2001 from Public Service Company of Colorado | City of Boulder: https://bouldercolorado.gov/news/powering-boulder-water . Height: the city's book says 175 ft (177 ft from bedrock, the NID figure) |
| Moffat Tunnel: 6.2 miles, opened February 1928, freight and Amtrak | Amtrak History: https://history.amtrak.com/archives/engine-338-exiting-moffat-tunnel ; Colorado Virtual Library: https://www.coloradovirtuallibrary.org/?p=3043 |

## Live Temperature
| Statement | Source |
|---|---|
| The temperatures (NOAA GFS + RRFS models via Open-Meteo, which is retiring HRRR; 64 points; the program asks every 15 min, the model values refresh about hourly) | Open-Meteo GFS API: https://open-meteo.com/en/docs/gfs-api (data CC BY 4.0, credit Open-Meteo: https://open-meteo.com/en/license). Synoptic Data was the source until 2026-11-30 |
| Wind, snow and rain this hour, and the 7-day forecast (same 64 points; hourly `rain` plus `showers`, `snowfall`, daily high, low and snowfall in town; fetched once an hour) | Open-Meteo GFS API, as above |
| Air cools about 3.5°F per 1,000 feet | National Weather Service fire weather glossary: https://www.weather.gov/okx/fireweatherglossary |
| Cold air sinks and pools in valleys on calm, clear nights | NWS: https://www.weather.gov/safety/fog-mountain-valley ; https://www.weather.gov/lmk/inversion |

## Mountains (added 2026-12-02)
| Statement | Source |
|---|---|
| Peaks, ski runs, lifts, the Continental Divide and the home-screen landmarks on the model | OpenStreetMap contributors (ODbL), Overpass download of 2026-12-02 (data as of 21:27 UTC), `map-data/osm_ski_landmarks.json`. The Divide is OSM's `natural=divide` line plus the Grand County line, which follows the Divide here (Wikipedia, North Arapaho Peak: "Continental Divide between Boulder and Grand counties") |
| Home screen contour lines, every 500 ft (not a slide statement) | Approximate: a smooth surface through the 109 OSM spot heights (peaks, passes, towns, lakes), not surveyed contours. Valleys between known points are only roughly right. `contours()` in `make_ski_landmarks.py`; the CartTerra DEM would give exact lines |
| The tallest peaks rise along the Divide on the western side (North Arapaho is about 6 km in from the west edge); 31 named peaks of 12,000 ft and higher; the three highest are North Arapaho, Apache and Navajo | OSM `ele` values in the file above |
| Bare rock, alpine tundra, snow and ice on the peaks slide | LANDFIRE Existing Vegetation Type (same data as the foliage topic), taken from picture 1 by colour |
| North Arapaho Peak is the highest, about 13,500 ft | NGS datasheet LL1357 (13,508 ft NAVD 88), USGS GNIS 178428 (13,502 ft NGVD 29). OSM gives 4,100 m (13,451 ft); the slide says "about 13,500" |
| Many peaks are named after Native American tribes (Apache, Navajo, Arikaree) | Indian Peaks Wilderness Alliance: https://www.indianpeakswilderness.org/post/native-american-history-of-the-indian-peaks-and-james-peak-wilderness-areas (names proposed by Ellsworth Bethel in 1914) |
| Eldora opened in the early 1960s (sources give 1961 to 1963), just west of Nederland; about 680 acres; Little Hawk (Miner-Denver, 1968) was its first chairlift. Dropped on 2026-12-05: "faces mostly north and east" (no source) and "oldest chairlift still running in Colorado" (no source; built 1968, not 1967) | Colorado Ski Country USA: https://www.coloradoski.com/resorts/eldora/ ; Colorado Ski History: https://coloradoskihistory.com/areahistory/eldora.html ; lift database: https://remontees-mecaniques.net/bdd/reportage-tsf2-little-hawk-miner-denver-7003.html |
| West of the Divide water flows toward the Pacific; east of it toward the Atlantic and the Gulf of Mexico | Continental Divide Trail Coalition: https://cdtcoalition.org/what-is-the-continental-divide/ ; USDA Forest Service CDT brochure: https://npshistory.com/publications/usfs/cdt/ |
| Rocky Mountain National Park is not on the model (not a slide statement; why there is no park slide) | Its south boundary runs just north of Ogalalla Peak (NPS: https://nps.gov/parkhistory/online_books/romo/toll/part2b.htm), north of the model's top edge (40.0987 N); no `national_park` boundary in the OSM download |

## Not verified, so not on the slides any more
Facts that were in the V1 text and were dropped because no source was checked: Nederland's population, the
17 miles to Boulder, the 1870s mining history, snowpack peaking in April or May, the 90 percent of collisions at
dawn and dusk, elk nearly wiped out by 1910, aspen groves as one plant, krummholz, limber pine ages.

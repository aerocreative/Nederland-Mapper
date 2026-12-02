# Sources for the touchscreen text (V2, 2026-11-11)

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
| Montane forest (ponderosa, Douglas-fir, lodgepole, aspen) to about 9,000 ft; spruce and fir above, to the last trees; tundra from about 11,400 ft | NPS, Rocky Mountain National Park, Natural Features & Ecosystems: https://www.nps.gov/romo/learn/nature/naturalfeaturesandecosystems.htm (the park brochure uses 9,000 and 11,400 ft; the web page says 11,000 ft) |
| Treeline, tree growth at the top of the forest | USGS, Ecology of Rocky Mountain National Park: https://www.usgs.gov/geology-and-ecology-of-national-parks/ecology-rocky-mountain-national-park |

## Water & Glaciers
| Statement | Source |
|---|---|
| Arapaho is the largest glacier in Colorado and lies in Boulder's watershed | "Twentieth-century Changes in the Thickness and Extent of Arapaho Glacier", Arctic, Antarctic, and Alpine Research 42(2), 2010: https://bioone.org/journals/arctic-antarctic-and-alpine-research/volume-42/issue-2/1938-4246-42.2.198/ ; https://en.wikipedia.org/wiki/Arapaho_Glacier |
| Arikaree Glacier is the source of North Boulder Creek | University of Colorado Mountain Research Station, field areas: https://www.colorado.edu/mrs/research/field-areas |
| Barker Dam opened in 1910; the reservoir can supply up to 40 percent of Boulder's water; it spills with snowmelt in late spring | City of Boulder / BASIN: https://bcn.boulder.co.us/basin/waterworks/barker.html ; https://bouldercolorado.gov/news/barker-dams-annual-spill-expected-next-week |
| Glacier positions; which creek each glacier drains to; the land that drains to Barker | USGS GNIS points and the model's own elevation data (cloud session, see MAP_SPEC.md) |
| Glacier timeline (added 2026-11-23): Arapaho measured since 1900; 0.34 km2 in 1900 (84 acres), 0.25 in 1960 (62), about 0.23 in 1973 (57), 0.16 in 1999 (40) | Haugen, Scambos, Pfeffer, Anderson 2010 (the paper above): 1900 and 1960 from Waldrop's 1964 plane-table map, 1973 from Johnson 1979, 1999 from a USGS aerial photograph of 13 Sep 1999. Numbers kept in `controller/glacier_record.py`; acres = km2 x 247.1, rounded |
| Thinning about 2.5 ft a year 1900-1960 (0.76 m), about 4 in a year 1960-2005 (0.10 m); thickest ice about 50 ft (about 15 m) | Haugen et al. 2010, abstract |
| The ice left sits in a shaded corner of its cirque, fed by avalanches, which slows its retreat; "may disappear in as few as 65 years" if recent trends continue | Haugen et al. 2010, abstract; Colorado State University glaciologist Dan McGrath in the Denver Gazette, 28 Sep 2025: https://www.denvergazette.com/2025/09/28/the-legacy-and-loss-of-colorados-once-mighty-glaciers/ |
| In 2026 (record low snow, record heat) Arapaho thinned nearly 10 ft (3 m), about double its rate of the five years before | Associated Press, 27 Oct 2026, quoting Dan McGrath, Colorado State University: https://www.ctvnews.ca/climate-and-environment/article/colorados-glaciers-thinned-dramatically-due-to-record-low-snow-and-heat-in-2026/ (same story: https://www.hotsr.com/news/2026/nov/01/colorados-glaciers-thinned-dramatically-due-to/) |
| On the model, the timeline disc has the measured area at the model's scale, centred on the GNIS point; it is a circle, not the glacier's outline | `scripts/make_glacier_timeline.py` (cloud session) |

| Eldora's ski runs on the Barker slide sit on land that drains to Barker (added 2026-12-02) | Runs: OpenStreetMap contributors (`map-data/osm_ski_landmarks.json`, downloaded 2026-12-02). The land: the model's own elevation data, as above. About 86 % of the run lines fall inside it; the picture shows only those parts |

## Animal Migration
| Statement | Source |
|---|---|
| Ranges, gathering areas, routes, highway crossings on the model | Colorado Parks and Wildlife, Species Activity Mapping (see MAP_SPEC.md) |
| More than 280,000 elk, the largest population in the world | CPW: https://cpw.state.co.us/species/elk |
| Elk calves are born from late May into June | NPS, Rocky Mountain National Park, Elk: https://www.nps.gov/romo/learn/nature/elk.htm |
| Wildlife crossings cut collisions by about 90 percent (State Highway 9; 92 % fewer crashes, 90 % fewer carcasses) | CDOT / CPW SH 9 monitoring 2015-2020: https://cpw.state.co.us/hwy9 |
| 24 moose released in North Park in 1978 and 1979; about 3,000 today; willows | CPW: https://cpw.state.co.us/moose-country ; NPS: https://www.nps.gov/articles/moose-research-in-rocky-mountain-national-park.htm |
| Mule deer feed on shrubs; some herds travel 60 to 70 miles between ranges | CPW mule deer pages and herd management plans: https://cpw.state.co.us/muledeer |
| A black bear eats about 20,000 calories a day in fall | CPW news release, 23 Aug 2024: https://cpw.state.co.us/news/08232024/cpw-reminds-people-remain-bear-aware-fall-bears-become-more-active |

## Nederland Infrastructure
| Statement | Source |
|---|---|
| Roads, buildings, power lines, railroad, dams on the model | OpenStreetMap contributors (ODbL): https://www.openstreetmap.org/copyright |
| Peak to Peak dates to 1918, Colorado's oldest scenic byway, Black Hawk to Estes Park | Recreation.gov: https://www.recreation.gov/gateways/13803 ; https://en.wikipedia.org/wiki/Peak_to_Peak_Scenic_Byway |
| Cold Springs Fire, July 2016: 528 acres, eight homes | Boulder Office of Disaster Management: https://boulderodm.gov/latest-updates-for-cold-springs-fire/ |
| Barker Dam is 175 feet tall, built for hydroelectric power, finished 1910 | Boulder Reporting Lab, 7 Apr 2026: https://boulderreportinglab.org/2026/04/07/wildfire-project-reveals-hidden-history-of-boulders-100-year-old-hydroelectric-system/ (the 175 ft figure comes from this one article) |
| The City of Boulder bought the dam in 2001 | https://en.wikipedia.org/wiki/Barker_Meadow_Reservoir |
| Moffat Tunnel: 6.2 miles, opened 1928, freight and Amtrak | https://en.wikipedia.org/wiki/Moffat_Tunnel |

## Live Temperature
| Statement | Source |
|---|---|
| The temperatures (NOAA GFS + HRRR models, 64 points, every 15 min) | Open-Meteo GFS API: https://open-meteo.com/en/docs/gfs-api (data CC BY 4.0, credit Open-Meteo: https://open-meteo.com/en/license). Synoptic Data was the source until 2026-11-30 |
| Air cools about 3.5°F per 1,000 feet | National Weather Service glossary: https://www.weather.gov/cae/weatherterms.html |
| Cold air sinks and pools in valleys on calm, clear nights | NWS Morristown: https://www.weather.gov/mrx/haltemp |

## Mountains (added 2026-12-02)
| Statement | Source |
|---|---|
| Peaks, ski runs, lifts, the Continental Divide and the home-screen landmarks on the model | OpenStreetMap contributors (ODbL), Overpass download of 2026-12-02 (data as of 21:27 UTC), `map-data/osm_ski_landmarks.json`. The Divide is OSM's `natural=divide` line plus the Grand County line, which follows the Divide here (Wikipedia, North Arapaho Peak: "Continental Divide between Boulder and Grand counties") |
| Home screen contour lines, every 1,000 ft (not a slide statement) | Approximate: a smooth surface through the 109 OSM spot heights (peaks, passes, towns, lakes), not surveyed contours. Valleys between known points are only roughly right. `contours()` in `make_ski_landmarks.py`; the CartTerra DEM would give exact lines |
| The tallest peaks stand along the western edge; 31 named peaks of 12,000 ft and higher; the three highest are North Arapaho, Apache and Navajo | OSM `ele` values in the file above |
| Bare rock, alpine tundra, snow and ice on the peaks slide | LANDFIRE Existing Vegetation Type (same data as the foliage topic), taken from picture 1 by colour |
| North Arapaho Peak is the highest, about 13,500 ft | https://en.wikipedia.org/wiki/North_Arapaho_Peak (13,508 ft, NGS/NAVD 88); https://en.wikipedia.org/wiki/Indian_Peaks_Wilderness (13,502 ft). OSM gives 4,100 m (13,451 ft); the slide says "about 13,500" |
| Many peaks are named after Native American tribes (Apache, Navajo, Arikaree) | https://en.wikipedia.org/wiki/Indian_Peaks_Wilderness (names proposed by Ellsworth Bethel; Apache, Arikaree, Kiowa, Navajo, Ogalalla and Pawnee Peak kept by the Board on Geographic Names) |
| Eldora opened in 1962, about 3 miles west of Nederland; 680 acres; slopes face mostly north and east; Little Hawk (1967) is the oldest operating chairlift in Colorado | https://en.wikipedia.org/wiki/Eldora_Mountain_Resort |
| West of the Divide water flows toward the Pacific; east of it toward the Atlantic and the Gulf of Mexico | Continental Divide Trail Coalition: https://cdtcoalition.org/what-is-the-continental-divide/ ; USDA Forest Service CDT brochure: https://npshistory.com/publications/usfs/cdt/ |
| Rocky Mountain National Park is not on the model (not a slide statement; why there is no park slide) | Its south boundary runs just north of Ogalalla Peak (NPS: https://nps.gov/parkhistory/online_books/romo/toll/part2b.htm), north of the model's top edge (40.0987 N); no `national_park` boundary in the OSM download |

## Not verified, so not on the slides any more
Facts that were in the V1 text and were dropped because no source was checked: Nederland's population, the
17 miles to Boulder, the 1870s mining history, snowpack peaking in April or May, the 90 percent of collisions at
dawn and dusk, elk nearly wiped out by 1910, aspen groves as one plant, krummholz, limber pine ages.

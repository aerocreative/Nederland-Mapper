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
| The readings | Synoptic Data: https://synopticdata.com |
| Air cools about 3.5°F per 1,000 feet | National Weather Service glossary: https://www.weather.gov/cae/weatherterms.html |
| Cold air sinks and pools in valleys on calm, clear nights | NWS Morristown: https://www.weather.gov/mrx/haltemp |

## Not verified, so not on the slides any more
Facts that were in the V1 text and were dropped because no source was checked: Nederland's population, the
17 miles to Boulder, the 1870s mining history, snowpack peaking in April or May, the 90 percent of collisions at
dawn and dusk, elk nearly wiped out by 1910, aspen groves as one plant, krummholz, limber pine ages.

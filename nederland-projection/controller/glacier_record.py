"""Measured size of Arapaho Glacier, the data behind the glacier timeline.

One place for these numbers: the touchscreen widget (glacier_timeline.py) and
the projection frames (scripts/make_glacier_timeline.py) both read them, so the
model and the screen can never disagree.

Only years in which someone actually measured the glacier are listed. Nothing
is filled in between them: the timeline steps from one measurement to the next.

Source for every row: Haugen, Scambos, Pfeffer and Anderson, "Twentieth-century
Changes in the Thickness and Extent of Arapaho Glacier, Front Range, Colorado",
Arctic, Antarctic, and Alpine Research 42(2), 198-209, 2010.
https://doi.org/10.1657/1938-4246-42.2.198
"""

KM2_TO_ACRES = 247.105

# view = the mapper view (Desktop folder number) that shows this year.
ARAPAHO_RECORD = [
    {"year": 1900, "km2": 0.34, "view": 24,
     "how": "estimate from photographs of about 1900 and Fenneman's 1902 map (Waldrop 1964); "
            "the same value was measured again from the digitized plane-table map (Haugen 2010)"},
    {"year": 1960, "km2": 0.25, "view": 25,
     "how": "plane-table survey, summers of 1959 and 1960 (Waldrop 1964); digitized by Haugen 2010"},
    {"year": 1973, "km2": 0.23, "view": 26,
     "how": "\"approximately 0.23 km2\", Johnson 1979, as cited by Haugen 2010"},
    {"year": 1999, "km2": 0.16, "view": 27,
     "how": "rectified USGS aerial photograph of 13 September 1999, 2 m pixels, uncertainty 5% (Haugen 2010)"},
]

# USGS GNIS point for Arapaho Glacier (same as MAP_SPEC.md and make_story_pictures.py).
ARAPAHO_LAT, ARAPAHO_LON = 40.02328, -105.64780


def acres(km2):
    """Whole acres, the unit visitors know (0.34 km2 = 84 acres)."""
    return int(round(km2 * KM2_TO_ACRES))

#!/usr/bin/env python3
"""Makes the glacier timeline pictures (mapper views 24 to 27).

Each picture is Arapaho Glacier in one year it was measured (1900, 1960, 1973,
1999). The touchscreen steps through them and the mapper's cross-dissolve
carries the projection from one measurement to the next.

Each picture holds:
  * A filled disc, ice white (235, 250, 255) like the glacier dots of view 11,
    covering exactly the measured area at true scale on the model. The disc is
    centred on the USGS GNIS point for the glacier. It shows HOW MUCH ground the
    ice covered, not its outline (no outlines for these years are on hand).
  * From 1960 on, a thin pale-blue (120, 180, 210) ring just outside the 1900
    size, so the loss stays visible against where the ice used to reach.
  * Nothing else: black = no light, no text, no "You are here" marker (the
    mapper draws that).

The picture is 1280 x 720 and the mapper stretches it onto the square model,
so the disc is drawn as a wide ellipse here and lands round on the model.
Sizes come from Web Mercator scale at the glacier's latitude, the same mapping
as MAP_SPEC.md, so the disc is the real area at the model's scale.

    python3 scripts/make_glacier_timeline.py              # into the Desktop folders
    python3 scripts/make_glacier_timeline.py --out DIR    # test: write into DIR instead

PIL only. The numbers live in controller/glacier_record.py.
"""
import argparse
import math
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "controller"))
from glacier_record import ARAPAHO_LAT, ARAPAHO_LON, ARAPAHO_RECORD  # noqa: E402
from make_ski_landmarks import draw_peaks  # noqa: E402

IMAGES_DIR = os.environ.get("NEDERLAND_IMAGES_DIR") or os.path.expanduser(
    "~/Desktop/Nederland Layer Images")
W, H = 1280, 720
SS = 8                                  # supersampling for clean edges on small shapes

# The model's footprint in Web Mercator metres (MAP_SPEC.md).
MERC_W, MERC_N = -11768878.90, 4880289.21
MERC_WIDTH, MERC_HEIGHT = 31526.65, 31620.76
EARTH_R = 6378137.0

ICE = (235, 250, 255)
RING_1900 = (120, 180, 210)
RING_PX = 1.5                           # ring width in picture rows (about 1 mm on an 18 in model)


def to_px(lat, lon):
    x = EARTH_R * math.radians(lon)
    y = EARTH_R * math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))
    return (x - MERC_W) / MERC_WIDTH * W, (MERC_N - y) / MERC_HEIGHT * H


def radii_px(km2, lat):
    """Half-axes in picture pixels of a circle of this ground area at this latitude."""
    r_ground = math.sqrt(km2 * 1e6 / math.pi)           # metres on the ground
    r_merc = r_ground / math.cos(math.radians(lat))     # Mercator metres
    return r_merc * W / MERC_WIDTH, r_merc * H / MERC_HEIGHT


def ellipse(draw, cx, cy, rx, ry, **kw):
    draw.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), **kw)


def frame(entry, first):
    big = Image.new("RGB", (W * SS, H * SS), (0, 0, 0))
    d = ImageDraw.Draw(big)
    cx, cy = (v * SS for v in to_px(ARAPAHO_LAT, ARAPAHO_LON))
    if entry is not first:
        # Ring just outside the 1900 edge (so the area inside it is the 1900 area),
        # drawn as two ellipses so it is equally thick all round on the model.
        rx, ry = (v * SS for v in radii_px(first["km2"], ARAPAHO_LAT))
        wy = RING_PX * SS
        wx = wy * (W / MERC_WIDTH) / (H / MERC_HEIGHT)
        ellipse(d, cx, cy, rx + wx, ry + wy, fill=RING_1900)
        ellipse(d, cx, cy, rx, ry, fill=(0, 0, 0))
    rx, ry = (v * SS for v in radii_px(entry["km2"], ARAPAHO_LAT))
    ellipse(d, cx, cy, rx, ry, fill=ICE)
    # North and South Arapaho Peak, the peaks the ice sits below (make_ski_landmarks.py).
    return draw_peaks(big.resize((W, H), Image.LANCZOS))


def folder(entry):
    return f"{entry['view']} Glacier - {entry['year']}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", help="write the numbered folders into this directory instead")
    a = ap.parse_args()
    root = a.out or IMAGES_DIR
    first = ARAPAHO_RECORD[0]
    for e in ARAPAHO_RECORD:
        d = os.path.join(root, folder(e))
        os.makedirs(d, exist_ok=True)
        name = f"{e['view']}_glacier_{e['year']}.png"
        tmp = os.path.join(d, "." + name + ".tmp.png")   # leading "." = ignored by the mapper
        frame(e, first).save(tmp, optimize=True)
        os.replace(tmp, os.path.join(d, name))
        rx, ry = radii_px(e["km2"], ARAPAHO_LAT)
        print(f"view {e['view']}: {e['year']} {e['km2']} km2, disc {2 * rx:.1f} x {2 * ry:.1f} px "
              f"-> {os.path.join(d, name)}")


if __name__ == "__main__":
    main()

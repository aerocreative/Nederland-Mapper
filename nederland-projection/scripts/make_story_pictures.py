#!/usr/bin/env python3
"""Makes the single-slide pictures of V2 (mapper views 11-16 and 21-23).

Every slide on the touchscreen projects its own, simpler picture. The Pi has no
GIS data, so these are DERIVED from the full pictures already installed in the
Desktop folder "Nederland Layer Images": parts are kept, dimmed or blacked out
by colour. Nothing new is surveyed here; if a full picture is replaced, run this
again.

    python3 scripts/make_story_pictures.py            # all of them
    python3 scripts/make_story_pictures.py water elk  # only some (water, elk, foliage)
    python3 scripts/make_story_pictures.py --out DIR  # test: write into DIR instead

  from 2 Water and Glaciers    -> 11 glaciers only, 12 glacier meltwater, 13 Barker drainage
  from 6 Wildlife - Elk        -> 14 summer, 15 winter, 16 routes and road crossings
  from 1 Foliage by Elevation  -> 21 around town, 22 high forest, 23 above the trees

(Views 17-20, infrastructure, come from make_infrastructure_map.py --view.)
PIL only. The projected pictures carry no words; black = no light.
"""
import argparse
import math
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from make_ski_landmarks import draw_runs

IMAGES_DIR = os.environ.get("NEDERLAND_IMAGES_DIR") or os.path.expanduser(
    "~/Desktop/Nederland Layer Images")
PIC_EXTS = (".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".gif", ".webp")
W, H = 1280, 720

# The model's footprint (same numbers as live_temperature.py / MAP_SPEC.md).
MODEL_W, MODEL_E = -105.721638, -105.438429
MODEL_S, MODEL_N = 39.881027, 40.098657

# Folder names of the views written here (the mapper only looks at the number).
FOLDERS = {
    11: "11 Water - Glaciers", 12: "12 Water - Glacier Meltwater", 13: "13 Water - Barker Reservoir",
    14: "14 Elk - Summer", 15: "15 Elk - Winter", 16: "16 Elk - Routes and Crossings",
    21: "21 Foliage - Around Town", 22: "22 Foliage - High Forest", 23: "23 Foliage - Above the Trees",
}

GLACIERS = {  # USGS GNIS points (from the cloud session's make_water_layer.py)
    "Arapaho": (40.02328, -105.64780), "Isabelle": (40.06328, -105.64498),
    "Navajo": (40.05583, -105.64639), "Arikaree": (40.05000, -105.64167),
    "Fair": (40.06008, -105.65716)}


def merc_y(lat):
    return math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))


def to_px(lat, lon):
    mn, ms = merc_y(MODEL_N), merc_y(MODEL_S)
    return ((lon - MODEL_W) / (MODEL_E - MODEL_W) * W, (mn - merc_y(lat)) / (mn - ms) * H)


def source(layer):
    """Newest picture in the Desktop folder whose name starts with `layer`."""
    best = None
    for name in os.listdir(IMAGES_DIR):
        head = name.split(" ")[0].split("_")[0]
        d = os.path.join(IMAGES_DIR, name)
        if head != str(layer) or not os.path.isdir(d):
            continue
        for f in os.listdir(d):
            p = os.path.join(d, f)
            if f[:1] not in ".~#" and f.lower().endswith(PIC_EXTS) and os.path.getsize(p) > 0:
                if best is None or os.path.getmtime(p) > best[0]:
                    best = (os.path.getmtime(p), p)
    if best is None:
        sys.exit(f"no picture found for view {layer} in {IMAGES_DIR}")
    im = Image.open(best[1]).convert("RGB")
    return im if im.size == (W, H) else im.resize((W, H), Image.LANCZOS)


def save(img, view, out_dir):
    d = os.path.join(out_dir or IMAGES_DIR, FOLDERS[view])
    os.makedirs(d, exist_ok=True)
    name = FOLDERS[view].lower().replace(" - ", "_").replace(" ", "_") + ".png"
    tmp = os.path.join(d, "." + name + ".tmp.png")      # leading "." = ignored by the mapper
    img.save(tmp, optimize=True)
    os.replace(tmp, os.path.join(d, name))
    print(f"wrote view {view}: {os.path.join(d, name)}")


# ---- small mask helpers ------------------------------------------------------

def classify(im, palette):
    """Index picture: every pixel gets the number of its nearest palette colour."""
    pal = Image.new("P", (1, 1))
    flat = [v for c in palette for v in c]
    pal.putpalette(flat + list(palette[0]) * (256 - len(palette)))
    return im.quantize(palette=pal, dither=Image.Dither.NONE)


def mask_of(index_img, classes):
    lut = [255 if v in classes else 0 for v in range(256)]
    return index_img.point(lut, "L")


def grow(mask, px):
    return mask.filter(ImageFilter.MaxFilter(px | 1))


def shrink(mask, px):
    return mask.filter(ImageFilter.MinFilter(px | 1))


def close_gaps(mask, px):
    """Fill gaps narrower than px (lines and stripes drawn on top of an area)."""
    return shrink(grow(mask, px), px)


def despeckle(mask):
    """Keep pixels with at least 10% of the 15 x 15 px around them in the mask: lines and stripes stay, stray dots go."""
    dense = mask.filter(ImageFilter.BoxBlur(7)).point(lambda v: 255 if v > 25 else 0)
    return ImageChops.multiply(mask, dense)


def dim(im, factor):
    return im.point(lambda v: int(v * factor))


BLACK = Image.new("RGB", (W, H), (0, 0, 0))


def flat(color):
    return Image.new("RGB", (W, H), color)


# ---- water: views 11, 12, 13 --------------------------------------------------

def draw_glaciers(img):
    """The five glaciers as bright dots with a soft halo (round on the model:
    the picture is stretched 1.78x across, so they are drawn as wide ellipses)."""
    ss = 3
    big = img.resize((W * ss, H * ss), Image.BILINEAR)
    d = ImageDraw.Draw(big)
    k = 1.78
    for lat, lon in GLACIERS.values():
        x, y = to_px(lat, lon)
        x, y = x * ss, y * ss
        for r, c in ((11, (0, 0, 0)), (10, (120, 200, 235)), (7.5, (0, 0, 0)), (6, (235, 250, 255))):
            d.ellipse((x - r * k * ss, y - r * ss, x + r * k * ss, y + r * ss), fill=c)
    return big.resize((W, H), Image.LANCZOS)


def make_water(out_dir):
    src = source(2)
    r, g, b = src.split()
    # Barker drainage area: the dark fill colour (0, 38, 58), with its streams filled in.
    fill = ImageChops.multiply(ImageChops.multiply(
        r.point(lambda v: 255 if v <= 8 else 0),
        g.point(lambda v: 255 if 30 <= v <= 46 else 0)),
        b.point(lambda v: 255 if 50 <= v <= 66 else 0))
    area = close_gaps(grow(shrink(fill, 3), 3), 21)
    # The reservoir sits on the edge of the area: add the lake colour next to it.
    lake = ImageChops.multiply(b.point(lambda v: 255 if v >= 200 else 0),
                               r.point(lambda v: 255 if v <= 40 else 0))
    lake = ImageChops.multiply(lake, grow(area, 41))
    region = grow(ImageChops.lighter(area, grow(lake, 5)), 13)   # + the pale outline

    # 13: only the land that drains to Barker, its streams and the reservoir, with
    # Eldora's ski runs on it (snow that feeds Barker; user, 2026-12-02).
    v13 = Image.composite(src, BLACK, region)
    save(Image.composite(draw_runs(v13, mono=(255, 255, 255)), v13, region), 13, out_dir)

    # 12: glaciers and their dotted meltwater paths bright, the creeks dim, no Barker area.
    pale = ImageChops.darker(ImageChops.darker(r, g), b).point(lambda v: 255 if v > 110 else 0)
    v12 = Image.composite(src, dim(src, 0.75), grow(pale, 3))
    v12 = Image.composite(BLACK, v12, region)
    save(draw_glaciers(v12), 12, out_dir)

    # 11: the five glaciers alone.
    save(draw_glaciers(BLACK.copy()), 11, out_dir)


# ---- elk: views 14, 15, 16 ----------------------------------------------------

ELK = [(0, 0, 0), (25, 85, 35), (49, 156, 65), (34, 80, 197), (62, 188, 243),
       (240, 246, 255), (255, 60, 185), (255, 225, 0), (255, 45, 45)]
(E_BLACK, E_SUMMER, E_SUMMER_CONC, E_WINTER, E_WINTER_CONC,
 E_SEVERE, E_CALVING, E_ROUTE, E_CROSSING) = range(9)


def make_elk(out_dir):
    src = source(6)
    idx = classify(src, ELK)
    gap = 15

    def area(classes):
        # Drop thin slivers first (blended edges of lines look like other colours),
        # then fill the gaps left by lines and stripes drawn on top.
        return close_gaps(grow(shrink(mask_of(idx, classes), 5), 5), gap)

    summer_seen = grow(shrink(mask_of(idx, {E_SUMMER, E_SUMMER_CONC}), 5), 5)
    summer_conc = area({E_SUMMER_CONC})
    winter_conc = close_gaps(area({E_WINTER_CONC, E_SEVERE}), 31)   # also closes holes left by crossings
    winter_any = ImageChops.lighter(area({E_WINTER, E_WINTER_CONC, E_SEVERE}), winter_conc)
    # Where both filled-in areas claim a pixel (their shared edge), what is really there decides.
    winter = ImageChops.multiply(winter_any, ImageChops.invert(summer_seen))
    summer = ImageChops.multiply(area({E_SUMMER, E_SUMMER_CONC}), ImageChops.invert(winter))

    # 14: high country used in summer (brighter where herds gather) + calving stripes.
    v = Image.composite(flat((30, 105, 45)), BLACK, summer)
    v = Image.composite(flat((60, 190, 80)), v, ImageChops.multiply(summer_conc, summer))
    v = Image.composite(flat((255, 80, 195)), v, despeckle(mask_of(idx, {E_CALVING})))
    save(v, 14, out_dir)

    # 15: winter range (brighter where herds gather).
    v = Image.composite(flat((40, 90, 225)), BLACK, winter)
    v = Image.composite(flat((80, 210, 255)), v, ImageChops.multiply(winter_conc, winter))
    save(v, 15, out_dir)

    # 16: both ranges dim, the routes between them and the road crossings bright.
    v = Image.composite(flat((14, 50, 22)), BLACK, summer)
    v = Image.composite(flat((16, 36, 92)), v, winter)
    v = Image.composite(flat((255, 225, 0)), v, grow(mask_of(idx, {E_ROUTE}), 3))
    v = Image.composite(flat((255, 45, 45)), v, grow(despeckle(mask_of(idx, {E_CROSSING})), 3))
    save(v, 16, out_dir)


# ---- foliage: views 21, 22, 23 (the same picture, one life zone lit) ----------

FOLIAGE = {
    "spruce_fir": (0, 110, 70), "lodgepole": (40, 170, 60), "ponderosa": (170, 200, 40),
    "mixed_conifer": (0, 160, 150), "limber": (170, 90, 220), "aspen": (255, 200, 0),
    "shrub": (220, 120, 40), "meadow": (150, 255, 120), "willow": (0, 220, 255),
    "tundra": (230, 150, 170), "rock": (120, 120, 125), "snow": (255, 255, 255),
    "water": (30, 70, 255), "dark": (0, 0, 0)}
ZONES = {21: ("ponderosa", "mixed_conifer", "lodgepole", "aspen"),
         22: ("spruce_fir", "limber"),
         23: ("tundra", "rock", "snow")}


def make_foliage(out_dir):
    src = source(1)
    names = list(FOLIAGE)
    idx = classify(src, [FOLIAGE[n] for n in names])
    faint = dim(src, 0.16)
    for view, zone in ZONES.items():
        lit = mask_of(idx, {names.index(n) for n in zone})
        save(Image.composite(src, faint, lit), view, out_dir)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", nargs="*", choices=["water", "elk", "foliage", []],
                    help="which sets to make (default: all)")
    ap.add_argument("--out", help="write the numbered folders into this directory instead")
    a = ap.parse_args()
    for name, fn in (("water", make_water), ("elk", make_elk), ("foliage", make_foliage)):
        if not a.what or name in a.what:
            fn(a.out)


if __name__ == "__main__":
    main()

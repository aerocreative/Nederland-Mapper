#!/usr/bin/env python3
"""Ski runs, peaks, the Continental Divide and named landmarks, from OpenStreetMap.

    python3 scripts/make_ski_landmarks.py              # views 0, 28, 29, 30 into the Desktop folders
    python3 scripts/make_ski_landmarks.py --out DIR    # write the numbered folders into DIR instead
    python3 scripts/make_ski_landmarks.py --fetch      # download the data again first

  0  Home screen: white, Eldora's runs in trail-sign colours, lifts, the Divide, and
     LANDMARKS with their names. Names are allowed on the home screen only (user,
     2026-12-02), like the mapper's "You are here" plate there.
  28 Mountains - Peaks      bare rock, tundra and snow (LANDFIRE, via picture 1) and the
                            named peaks of 12,000 ft and higher; the three highest larger
  29 Mountains - Eldora     Eldora's downhill and Nordic runs and lifts
  30 Mountains - Divide     the Continental Divide, the land on each side tinted

Slide pictures carry no text. make_story_pictures.py (view 13) and
make_glacier_timeline.py (views 24-27) also draw from here: draw_runs(), draw_peaks().
Text is squeezed across by STRETCH so it reads normally once the 1280 x 720 picture
is stretched over the square model.

Data: map-data/osm_ski_landmarks.json, (c) OpenStreetMap contributors, ODbL. PIL only.
"""
import argparse
import json
import os

from PIL import Image, ImageDraw, ImageFont

from make_infrastructure_map import (C_LIFT, DATA_DIR, MODEL_E, MODEL_N, MODEL_S, MODEL_W, OUT_H, OUT_W, SS,
                                     centre, dashed, fetch, geom, line, xy)

DATA_FILE = os.path.join(DATA_DIR, "osm_ski_landmarks.json")
IMAGES_DIR = os.environ.get("NEDERLAND_IMAGES_DIR") or os.path.expanduser(
    "~/Desktop/Nederland Layer Images")
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"   # same as the mapper's marker
STRETCH = 1.783                                                 # LayerSource markerStretch

QUERY = """[out:json][timeout:240][bbox:39.881027,-105.721638,40.098657,-105.438429];
(
  way["piste:type"]; relation["piste:type"];
  way["aerialway"]; nwr["landuse"="winter_sports"];
  node["natural"~"^(peak|saddle)$"]["name"]; nwr["mountain_pass"="yes"];
  way["natural"="divide"];
  rel["boundary"="administrative"]["admin_level"="6"]["name"="Grand County"];
  node["place"~"^(town|village|hamlet)$"];
  nwr["natural"="water"]["name"];
);
out geom;"""

# Colours. Runs: the North American trail signs (black diamond is white on the dark slides).
RUN_WHITE = {"easy": (0, 150, 70), "intermediate": (0, 90, 200), "advanced": (0, 0, 0), "expert": (0, 0, 0)}
RUN_DARK = {"easy": (40, 220, 90), "intermediate": (50, 140, 255), "advanced": (255, 255, 255),
            "expert": (255, 255, 255)}
NORDIC_DARK = (200, 200, 200)
DIVIDE = (255, 205, 60)
WEST, EAST = (18, 42, 95), (80, 52, 18)        # land draining to the Pacific / to the Gulf of Mexico
INK = (25, 25, 25)                             # home screen symbols and names
CONTOUR_INK = (120, 95, 65)                    # contour labels
PEAK = (235, 245, 255)
ROCK, TUNDRA, SNOW = (150, 100, 55), (75, 52, 30), (245, 248, 255)   # view 28, from LANDFIRE classes
HIGH_FT = 12000                                # view 28 shows peaks this high and up
CONTOUR_FT = 500                               # home screen contour interval (user, 2026-12-02)
CONTOUR = (155, 135, 110)                      # light brown, under everything else

# Home screen: (OSM name, OSM key the element must have, label, symbol, label side).
LANDMARKS = [
    ("North Arapaho Peak", "natural", "North Arapaho Peak", "peak", "e"),
    ("Apache Peak", "natural", "Apache Peak", "peak", "e"),
    ("Arapaho Pass", "mountain_pass", "Arapaho Pass", "pass", "w"),
    ("Rollins Pass", "mountain_pass", "Rollins Pass", "pass", "e"),
    ("Eldora", "landuse", "Eldora Mountain Resort", "none", "n"),
    ("Brainard Lake", "natural", "Brainard Lake", "dot", "s"),
    ("Barker Reservoir", "natural", "Barker Reservoir", "none", "s"),
    ("Nederland", "place", "Nederland", "town", "w"),
    ("Eldora", "place", "Eldora", "town", "n"),
    ("Ward", "place", "Ward", "town", "e"),
    ("Rollinsville", "place", "Rollinsville", "town", "e"),
]
ARAPAHO_PEAKS = ["North Arapaho Peak", "South Arapaho Peak"]   # glacier slides: "below the peaks"

_cache = {}


def load():
    if "els" not in _cache:
        with open(DATA_FILE) as f:
            _cache["els"] = json.load(f)["elements"]
    return _cache["els"]


def runs():
    """(points, difficulty, kind) for every downhill or Nordic run (no run areas)."""
    out = []
    for el in load():
        t = el.get("tags", {})
        kind = t.get("piste:type")
        if kind in ("downhill", "nordic") and t.get("area") != "yes":
            diff = t.get("piste:difficulty", "intermediate")
            diff = diff if diff in RUN_WHITE else "intermediate"
            out += [(pts, diff, kind) for pts in geom(el)]
    return out


def lifts():
    return [pts for el in load() if el.get("tags", {}).get("aerialway") not in (None, "pylon")
            for pts in geom(el)]


def divide():
    """The Continental Divide as one south-to-north line, supersampled points.
    Inside the footprint the Grand County line follows the Divide (OSM tags most of
    it natural=divide too), so its ways are chained end to end."""
    segs = {}
    for el in load():
        t = el.get("tags", {})
        if el["type"] == "relation" and t.get("name") == "Grand County" and t.get("admin_level") == "6":
            for m in el.get("members", []):
                if m.get("type") == "way" and m.get("geometry"):
                    segs[m["ref"]] = [(p["lat"], p["lon"]) for p in m["geometry"] if p]
        elif el["type"] == "way" and t.get("natural") == "divide":
            segs[el["id"]] = [(p["lat"], p["lon"]) for p in el["geometry"]]
    inside = lambda la, lo: MODEL_S <= la <= MODEL_N and MODEL_W <= lo <= MODEL_E  # noqa: E731
    segs = [s for s in segs.values() if any(inside(*p) for p in s)]   # the county's other edges are far away
    assert segs, "no Continental Divide in the data"
    chain = min(segs, key=lambda s: min(s[0][0], s[-1][0]))     # start at the southernmost
    segs.remove(chain)
    if chain[0][0] > chain[-1][0]:
        chain.reverse()
    while segs:                                                   # add the way that touches the end
        end = chain[-1]
        nxt = next((s for s in segs if end in (s[0], s[-1])), None)
        if nxt is None:
            break
        segs.remove(nxt)
        chain += (nxt if nxt[0] == end else nxt[::-1])[1:]
    return [xy(la, lo) for la, lo in chain]


def find(name, key):
    for el in load():
        t = el.get("tags", {})
        if t.get("name") == name and key in t:
            p = centre(el)
            if p:
                return p
    raise SystemExit(f"landmark not in the data: {name} ({key})")


def peaks(min_ft=0):
    out = []
    for el in load():
        t = el.get("tags", {})
        if t.get("natural") == "peak" and t.get("name") and "ele" in t:
            ft = float(t["ele"]) / 0.3048
            if ft >= min_ft:
                out.append((ft, t["name"], xy(el["lat"], el["lon"])))
    return sorted(out, reverse=True)


def spot_heights():
    """(x, y, metres) for every peak, pass, settlement and lake with an elevation in
    the OSM data. Values outside the model's range are mistakes in OSM (a few lakes in
    the wrong unit) and are skipped."""
    out = []
    for el in load():
        t = el.get("tags", {})
        if "ele" not in t or not (t.get("natural") in ("peak", "saddle", "water") or "place" in t
                                  or t.get("mountain_pass") == "yes"):
            continue
        try:
            m = float(t["ele"])
        except ValueError:
            continue
        p = centre(el)
        if p and 2200 <= m <= 4200:
            out.append((p[0], p[1], m))
    return out


def contours(step_ft=CONTOUR_FT, n=360):
    """Approximate contour lines, [(feet, [points...]), ...] in supersampled pixels.
    shortcut: a smooth surface through the OSM spot heights, not a survey; the valleys
    between known points are only roughly right. Upgrade: contour the CartTerra DEM.
    Needs numpy, scipy and scikit-image (cloud session; not installed on the Pi)."""
    import numpy as np
    from scipy.interpolate import RBFInterpolator
    from skimage.measure import find_contours
    pts = np.array(spot_heights())
    W, H = OUT_W * SS, OUT_H * SS
    k = STRETCH                       # work in model-true proportions: x shrunk to match y
    f = RBFInterpolator(np.c_[pts[:, 0] / k, pts[:, 1]], pts[:, 2], kernel="thin_plate_spline", smoothing=20.0)
    gy, gx = np.mgrid[0:H:complex(0, n), 0:W:complex(0, n)]
    z = f(np.c_[gx.ravel() / k, gy.ravel()]).reshape(n, n)
    z = np.clip(z, pts[:, 2].min(), pts[:, 2].max())          # no invented highs or lows
    out = []
    for ft in range(step_ft * (int(z.min() / 0.3048) // step_ft + 1), int(z.max() / 0.3048) + 1, step_ft):
        for c in find_contours(z, ft * 0.3048):
            if len(c) > 8:
                out.append((ft, [(cx * W / (n - 1), cy * H / (n - 1)) for cy, cx in c]))
    return out


# ---- drawing -----------------------------------------------------------------

def big(img):
    return img.resize((OUT_W * SS, OUT_H * SS), Image.BILINEAR)


def small(b):
    return b.convert("RGB").resize((OUT_W, OUT_H), Image.LANCZOS)


def symbol(d, p, kind, color, halo, size=7.0):
    """Round / square / upright on the model: drawn narrower across by STRETCH."""
    x, y = p
    r = size * SS
    rx = r / STRETCH
    if kind == "peak":
        d.polygon([(x, y - r), (x + rx * 1.2, y + r * 0.75), (x - rx * 1.2, y + r * 0.75)],
                  fill=color, outline=halo, width=SS)
    elif kind == "town":
        d.rectangle((x - rx * 0.8, y - r * 0.8, x + rx * 0.8, y + r * 0.8), fill=color, outline=halo, width=SS)
    elif kind == "pass":                      # a diamond: a low point between two peaks
        d.polygon([(x, y - r * 0.8), (x + rx * 0.8, y), (x, y + r * 0.8), (x - rx * 0.8, y)],
                  fill=color, outline=halo, width=SS)
    elif kind == "dot":
        d.ellipse((x - rx * 0.6, y - r * 0.6, x + rx * 0.6, y + r * 0.6), fill=color, outline=halo, width=SS)


def label(b, p, text, side, gap_px, color=INK, size=13):
    """Dark name with a white halo beside a symbol, squeezed across by STRETCH."""
    font = ImageFont.truetype(FONT, size * SS)
    l, t, r, bt = font.getbbox(text, stroke_width=2 * SS)
    tile = Image.new("RGBA", (r - l, bt - t), (0, 0, 0, 0))
    ImageDraw.Draw(tile).text((-l, -t), text, font=font, fill=color + (255,),
                              stroke_width=2 * SS, stroke_fill=(255, 255, 255, 255))
    tile = tile.resize((max(1, round(tile.width / STRETCH)), tile.height), Image.LANCZOS)
    x, y = p
    gx, gy = gap_px * SS / STRETCH, gap_px * SS
    pos = {"e": (x + gx, y - tile.height / 2), "w": (x - gx - tile.width, y - tile.height / 2),
           "n": (x - tile.width / 2, y - gy - tile.height), "s": (x - tile.width / 2, y + gy),
           "c": (x - tile.width / 2, y - tile.height / 2)}[side]
    b.alpha_composite(tile, (round(pos[0]), round(pos[1])))


def draw_runs(img, on_dark=True, width=1.6, mono=None):
    """Ski runs onto a 1280 x 720 picture (returns a new picture); mono = one colour for all."""
    b = big(img)
    d = ImageDraw.Draw(b)
    for pts, diff, kind in sorted(runs(), key=lambda r: r[2] == "downhill"):   # Nordic underneath
        color = mono or (RUN_DARK if on_dark else RUN_WHITE)[diff]
        if kind == "nordic":
            dashed(d, pts, mono or (NORDIC_DARK if on_dark else (110, 110, 110)), width * 0.6, 4, 3)
        else:
            line(d, pts, color, width)
    return small(b)


def draw_peaks(img, names=ARAPAHO_PEAKS, size=6.0):
    """Small pale peak triangles (no names) onto a dark 1280 x 720 picture."""
    b = big(img)
    d = ImageDraw.Draw(b)
    for n in names:
        symbol(d, find(n, "natural"), "peak", PEAK, (0, 0, 0), size)
    return small(b)


def view_home():
    b = big(Image.new("RGB", (OUT_W, OUT_H), (255, 255, 255)))
    d = ImageDraw.Draw(b)
    lines = contours()
    for _ft, pts in lines:
        line(d, pts, CONTOUR, 0.9)
    b = draw_runs(small(b), on_dark=False, width=1.4)
    b = big(b).convert("RGBA")
    d = ImageDraw.Draw(b)
    # One label per level, on its longest line, at the spot farthest from names, runs and other labels.
    busy = [find(n, k) for n, k, *_ in LANDMARKS] + [p for r in runs() for p in r[0][::4]]
    done = set()
    for ft, pts in sorted(lines, key=lambda l: -len(l[1])):
        if ft in done:
            continue
        done.add(ft)
        W, H = OUT_W * SS, OUT_H * SS
        ok = [p for p in pts[::3] if 0.04 * W < p[0] < 0.96 * W and 0.04 * H < p[1] < 0.96 * H] or pts
        spot = max(ok, key=lambda p: min(((p[0] - q[0]) / STRETCH) ** 2 + (p[1] - q[1]) ** 2 for q in busy))
        busy.append(spot)
        label(b, spot, f"{ft:,} ft", "c", 0, color=CONTOUR_INK, size=11)
    for pts in lifts():
        line(d, pts, (120, 120, 120), 0.8)
    dashed(d, divide(), (95, 95, 95), 1.2, 7, 4)
    for name, key, text, kind, side in LANDMARKS:
        p = find(name, key)
        symbol(d, p, kind, INK, (255, 255, 255))
        label(b, p, text, side, 32 if kind == "none" else 9)
    return small(b)


def view_peaks():
    """LANDFIRE's bare rock (brown), alpine tundra (dim brown) and snow and ice (white),
    taken from the foliage picture (view 1), with the peaks on top."""
    from make_story_pictures import FOLIAGE, classify, mask_of, source   # lazy: that module imports this one
    names = list(FOLIAGE)
    idx = classify(source(1), [FOLIAGE[n] for n in names])
    img = Image.new("RGB", (OUT_W, OUT_H))
    for name, color in (("tundra", TUNDRA), ("rock", ROCK), ("snow", SNOW)):
        img.paste(color, mask=mask_of(idx, {names.index(name)}))
    b = big(img)
    d = ImageDraw.Draw(b)
    for i, (ft, _name, p) in enumerate(peaks(HIGH_FT)):
        top = i < 3
        symbol(d, p, "peak", PEAK if top else (150, 160, 175), (0, 0, 0), 14.0 if top else 8.5)
    return small(b)


def view_eldora():
    img = draw_runs(Image.new("RGB", (OUT_W, OUT_H)), on_dark=True, width=1.8)
    b = big(img)
    d = ImageDraw.Draw(b)
    for pts in lifts():
        line(d, pts, C_LIFT, 1.0)
    return small(b)


def view_divide():
    line_pts = divide()
    W, H = OUT_W * SS, OUT_H * SS
    b = Image.new("RGB", (W, H), EAST)
    d = ImageDraw.Draw(b)
    # West of the line: the line itself closed round the picture's west edge.
    d.polygon(line_pts + [(-W, line_pts[-1][1]), (-W, line_pts[0][1])], fill=WEST)
    line(d, line_pts, DIVIDE, 3.0)
    return small(b)


VIEWS = [(0, "0 Home Screen", "0_home.png", view_home),
         (28, "28 Mountains - Peaks", "28_mountains_peaks.png", view_peaks),
         (29, "29 Mountains - Eldora", "29_mountains_eldora.png", view_eldora),
         (30, "30 Mountains - Divide", "30_mountains_divide.png", view_divide)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fetch", action="store_true", help="download the map data again first")
    ap.add_argument("--out", help="write the numbered folders into this directory instead")
    a = ap.parse_args()
    if (a.fetch or not os.path.exists(DATA_FILE)) and not fetch(QUERY, DATA_FILE):
        raise SystemExit("no map data")
    assert runs() and lifts(), "no ski runs in the data"
    for view, folder, name, fn in VIEWS:
        d = os.path.join(a.out or IMAGES_DIR, folder)
        os.makedirs(d, exist_ok=True)
        tmp = os.path.join(d, "." + name + ".tmp.png")      # leading "." = ignored by the mapper
        fn().save(tmp, optimize=True)
        os.replace(tmp, os.path.join(d, name))
        print(f"wrote view {view}: {os.path.join(d, name)}")


if __name__ == "__main__":
    main()

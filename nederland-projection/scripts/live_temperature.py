#!/usr/bin/env python3
"""Live temperature picture for projection layer 5.

Reads the current air temperature from Open-Meteo (NOAA GFS and RRFS models,
see open_meteo.py) at 64 points over the terrain model, blends them into a soft
gradient (a Gaussian-weighted average, see RADIUS) in 1-degree colour bands
(purple 0F -> blue 32F -> yellow 66F -> red 100F) and writes a 1280x720 PNG that NederlandMapper shows as
layer 5. No API key. Started as a port of the p5.js sketch p5/Code.txt.

The mapper picks the file up by itself (it watches bin/data/layers/), so
nothing else has to talk to it. The picture is written atomically; if a fetch
fails the previous picture stays on the projector.

Usage:  live_temperature.py            loop forever (every 15 min)
        live_temperature.py --once     one update, then exit
        live_temperature.py --demo     no network: made-up points (for testing)
"""
import argparse
import json
import math
import os
import random
import sys
import time

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import open_meteo  # noqa: E402

# The picture must cover EXACTLY the area of the printed terrain model, because
# it is stretched onto the same mapped quad as every other layer. These are the
# model's edges (Web Mercator / EPSG:3857 box of the CartTerra export, see the
# "Nederland map spec"). Until 2026-11-11 this script drew a 10-mile square
# around 39.982,-105.509 instead, which put every point in the wrong place
# on the model (the model is about 15 miles across).
W, E = open_meteo.MODEL_W, open_meteo.MODEL_E   # longitude of the west / east edge
S, N = open_meteo.MODEL_S, open_meteo.MODEL_N   # latitude of the south / north edge
REFRESH_S = 15 * 60                # Open-Meteo's current values change every 15 min
RETRY_S = 60                       # after a failed fetch

# Same stops as TEMP_KEY in controller/exhibit_content.py: change them together.
T_FROST, T_COLD, T_MID, T_HOT = 0, 32, 66, 100
FROST, COLD, MID, HOT = (140, 30, 230), (0, 70, 255), (255, 225, 0), (230, 0, 0)
BAND = 1
# How far each grid point's reading spreads, in model widths (the points are 0.125 apart). Bigger is
# smoother but flattens the warmest and coldest spots; inverse-distance weighting drew a ring round every point.
RADIUS = 0.12
GRID_W, GRID_H = 160, 90           # interpolated at this size, then enlarged
OUT_W, OUT_H = 1280, 720


def merc_y(lat):
    """Web Mercator northing (unit sphere); the model is north-up in this projection."""
    return math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))


def to_uv(lat, lon):
    """Position on the model: u = 0 west edge .. 1 east edge, v = 0 north edge .. 1 south edge."""
    return ((lon - W) / (E - W),
            (merc_y(N) - merc_y(lat)) / (merc_y(N) - merc_y(S)))


DEFAULT_OUT = os.path.join(os.environ.get("OF_APP_DIR") or
                           os.path.expanduser("~/openFrameworks/apps/myApps/NederlandMapper"),
                           "bin/data/layers/5_live_temperature.png")
# Summary for the touchscreen ("Latest readings ..."), in RAM.
SUMMARY = os.path.join(os.environ.get("XDG_RUNTIME_DIR") or "/tmp", "nederland", "live_temperature.json")


def log(msg):
    print(f"[live-temp {time.strftime('%H:%M:%S')}] {msg}", flush=True)


def blend(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def temp_rgb(t):
    if t <= T_COLD:
        return blend(FROST, COLD, min(max((t - T_FROST) / (T_COLD - T_FROST), 0), 1))
    if t <= T_MID:
        return blend(COLD, MID, min(max((t - T_COLD) / (T_MID - T_COLD), 0), 1))
    return blend(MID, HOT, min(max((t - T_MID) / (T_HOT - T_MID), 0), 1))


def fetch_points():
    """[(u, v, temp_F)] with u,v in 0..1 across the model (v=0 is north)."""
    return [(*to_uv(p["lat"], p["lon"]), p["temp_f"]) for p in open_meteo.fetch()]


def demo_points():
    rnd = random.Random(7)
    return [(rnd.random(), rnd.random(), 30 + 40 * rnd.random()) for _ in range(14)]


def interpolate(points):
    """Temperature grid GRID_W x GRID_H as a PIL 'F' image: Gaussian-weighted average of the points."""
    k = -0.5 / RADIUS ** 2
    vals = []
    for j in range(GRID_H):
        v = (j + 0.5) / GRID_H
        for i in range(GRID_W):
            u = (i + 0.5) / GRID_W
            num = den = 0.0
            for pu, pv, t in points:
                w = math.exp(k * ((u - pu) ** 2 + (v - pv) ** 2))
                num += w * t
                den += w
            vals.append(num / den)
    im = Image.new("F", (GRID_W, GRID_H))
    im.putdata(vals)
    return im


def render(points):
    lo, hi = -30.0, 120.0                          # temperature range of the 0..255 scale
    if points:
        grid = interpolate(points).resize((OUT_W, OUT_H), Image.BILINEAR)
        level = grid.point(lambda t: (t - lo) * 255.0 / (hi - lo)).convert("L")
        luts = [[], [], []]
        for v in range(256):
            t = lo + v * (hi - lo) / 255.0
            c = temp_rgb(math.floor(t / BAND) * BAND + BAND / 2)
            for k in range(3):
                luts[k].append(int(c[k] + 0.5))
        img = Image.merge("RGB", [level.point(luts[k]) for k in range(3)])
    else:
        img = Image.new("RGB", (OUT_W, OUT_H), (0, 0, 0))
    return img


def write_atomic(img, out):
    os.makedirs(os.path.dirname(out), exist_ok=True)
    tmp = os.path.join(os.path.dirname(out), "." + os.path.basename(out) + ".tmp.png")  # leading "." = ignored by the mapper
    img.save(tmp, "PNG")
    os.replace(tmp, out)


def update(out, demo):
    points = demo_points() if demo else fetch_points()
    write_atomic(render(points), out)
    temps = [p[2] for p in points]
    if not demo:
        os.makedirs(os.path.dirname(SUMMARY), exist_ok=True)
        with open(SUMMARY + ".tmp", "w") as f:
            json.dump({"time": time.time(), "points": len(points),
                       "min": min(temps), "max": max(temps)}, f)
        os.replace(SUMMARY + ".tmp", SUMMARY)
    log(f"{len(points)} points, {min(temps):.0f}-{max(temps):.0f}F -> {out}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--demo", action="store_true", help="made-up points, no network")
    ap.add_argument("--out", default=DEFAULT_OUT)
    a = ap.parse_args()
    while True:
        try:
            update(a.out, a.demo)
            ok = True
        except Exception as e:           # network down, API error, ...: keep the old picture
            log(f"update failed ({type(e).__name__}: {e}); keeping the previous picture")
            ok = False
        if a.once:
            sys.exit(0 if ok else 1)
        time.sleep(REFRESH_S if ok else RETRY_S)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Live temperature picture for projection layer 5.

Ported from the p5.js sketch Code.txt: fetches the latest air temperature of
the weather stations inside the area of the terrain model from the Synoptic Data API,
interpolates them (inverse-distance weighting) into 1-degree colour bands
(blue 32F -> yellow 66F -> red 100F), draws the stations on top and writes a
1280x720 PNG that NederlandMapper shows as layer 5.

The mapper picks the file up by itself (it watches bin/data/layers/), so
nothing else has to talk to it. The picture is written atomically; if a fetch
fails the previous picture stays on the projector.

The API key is NOT in this file. Put it (alone on one line) in
    ~/.config/nederland/synoptic_key        (chmod 600)
or in the environment variable SYNOPTIC_API_KEY.

Usage:  live_temperature.py            loop forever (every 10 min)
        live_temperature.py --once     one update, then exit
        live_temperature.py --demo     no network: fake stations (for testing)
"""
import argparse
import json
import math
import os
import random
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from PIL import Image, ImageDraw, ImageFont

# The picture must cover EXACTLY the area of the printed terrain model, because
# it is stretched onto the same mapped quad as every other layer. These are the
# model's edges (Web Mercator / EPSG:3857 box of the CartTerra export, see the
# "Nederland map spec"). Until 2026-11-11 this script drew a 10-mile square
# around 39.982,-105.509 instead, which put every station in the wrong place
# on the model (the model is about 15 miles across).
MODEL_W, MODEL_E = -105.721638, -105.438429     # longitude of the west / east edge
MODEL_S, MODEL_N = 39.881027, 40.098657         # latitude of the south / north edge
REFRESH_S = 10 * 60
RETRY_S = 60                       # after a failed fetch

T_COLD, T_MID, T_HOT = 32, 66, 100
COLD, MID, HOT = (0, 70, 255), (255, 225, 0), (230, 0, 0)
BAND = 1
GRID_W, GRID_H = 160, 90           # interpolated at this size, then enlarged
OUT_W, OUT_H = 1280, 720
MAX_AGE_MIN = 60                   # station reports older than this are ignored

W, E, S, N = MODEL_W, MODEL_E, MODEL_S, MODEL_N


def merc_y(lat):
    """Web Mercator northing (unit sphere); the model is north-up in this projection."""
    return math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))


def to_uv(lat, lon):
    """Position on the model: u = 0 west edge .. 1 east edge, v = 0 north edge .. 1 south edge."""
    return ((lon - W) / (E - W),
            (merc_y(N) - merc_y(lat)) / (merc_y(N) - merc_y(S)))


# One query circle that contains the whole model (centre of the box, radius to a corner).
CENTER_LAT, CENTER_LON = (S + N) / 2, (W + E) / 2
_dy = (N - S) / 2 * 69.0
_dx = (E - W) / 2 * 69.0 * math.cos(math.radians(CENTER_LAT))
QUERY_RADIUS_MI = math.hypot(_dx, _dy) + 0.5

KEY_FILE = os.path.expanduser("~/.config/nederland/synoptic_key")
DEFAULT_OUT = os.path.join(os.environ.get("OF_APP_DIR") or
                           os.path.expanduser("~/openFrameworks/apps/myApps/NederlandMapper"),
                           "bin/data/layers/5_live_temperature.png")
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
# Summary for the touchscreen ("Latest readings ..."), in RAM.
SUMMARY = os.path.join(os.environ.get("XDG_RUNTIME_DIR") or "/tmp", "nederland", "live_temperature.json")


def log(msg):
    print(f"[live-temp {time.strftime('%H:%M:%S')}] {msg}", flush=True)


def blend(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def temp_rgb(t):
    if t <= T_MID:
        return blend(COLD, MID, min(max((t - T_COLD) / (T_MID - T_COLD), 0), 1))
    return blend(MID, HOT, min(max((t - T_MID) / (T_HOT - T_MID), 0), 1))


def read_key():
    key = os.environ.get("SYNOPTIC_API_KEY", "").strip()
    if not key:
        try:
            with open(KEY_FILE) as f:
                key = f.read().strip()
        except OSError:
            pass
    return key


def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "nederland-projection/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def fetch_points(key):
    """[(u, v, temp_F)] with u,v in 0..1 across the mapped area (v=0 is north)."""
    try:
        token = get_json("https://api.synopticdata.com/v2/auth?apikey="
                         + urllib.parse.quote(key)).get("TOKEN") or key
    except (urllib.error.URLError, ValueError, OSError):
        token = key                      # same fallback as Code.txt
    q = urllib.parse.urlencode({
        "radius": f"{CENTER_LAT:.5f},{CENTER_LON:.5f},{QUERY_RADIUS_MI:.2f}",
        "vars": "air_temp", "within": MAX_AGE_MIN, "units": "english", "token": token})
    data = get_json("https://api.synopticdata.com/v2/stations/latest?" + q)
    summary = data.get("SUMMARY") or {}
    if summary.get("RESPONSE_CODE") != 1:
        raise RuntimeError("API error: " + str(summary.get("RESPONSE_MESSAGE")))
    points = []
    for st in data.get("STATION") or []:
        try:
            t = st["OBSERVATIONS"]["air_temp_value_1"]["value"]
            lat, lon = float(st["LATITUDE"]), float(st["LONGITUDE"])
        except (KeyError, TypeError, ValueError):
            continue
        if t is None or not (S <= lat <= N and W <= lon <= E):
            continue
        u, v = to_uv(lat, lon)
        points.append((u, v, float(t)))
    return points


def demo_points():
    rnd = random.Random(7)
    return [(rnd.random(), rnd.random(), 30 + 40 * rnd.random()) for _ in range(14)]


def interpolate(points):
    """Temperature grid GRID_W x GRID_H as a PIL 'F' image (IDW, as in Code.txt)."""
    vals = []
    for j in range(GRID_H):
        v = (j + 0.5) / GRID_H
        for i in range(GRID_W):
            u = (i + 0.5) / GRID_W
            num = den = 0.0
            hit = None
            for pu, pv, t in points:
                d2 = (u - pu) ** 2 + (v - pv) ** 2
                if d2 < 1e-10:
                    hit = t
                    break
                w = 1.0 / d2           # inverse distance weighting, power 2
                num += w * t
                den += w
            vals.append(hit if hit is not None else num / den)
    im = Image.new("F", (GRID_W, GRID_H))
    im.putdata(vals)
    return im


def render(points):
    lo, hi = 0.0, 120.0                           # temperature range of the 0..255 scale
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

    # No words on the model (MAP_SPEC.md): each station is a ringed dot in its own
    # colour. The readings and the time are on the touchscreen (summary JSON).
    d = ImageDraw.Draw(img)
    for u, v, t in points:
        x, y = u * OUT_W, v * OUT_H
        c = tuple(int(a) for a in temp_rgb(t))
        # wide ellipses: the picture is stretched 1.78x across on the model
        d.ellipse((x - 16, y - 9, x + 16, y + 9), fill=(0, 0, 0))
        d.ellipse((x - 13, y - 7.5, x + 13, y + 7.5), fill=(255, 255, 255))
        d.ellipse((x - 9, y - 5, x + 9, y + 5), fill=c)
    return img


def write_atomic(img, out):
    os.makedirs(os.path.dirname(out), exist_ok=True)
    tmp = os.path.join(os.path.dirname(out), "." + os.path.basename(out) + ".tmp.png")  # leading "." = ignored by the mapper
    img.save(tmp, "PNG")
    os.replace(tmp, out)


def update(key, out, demo):
    points = demo_points() if demo else fetch_points(key)
    if not points:
        raise RuntimeError("no stations reported a temperature")
    write_atomic(render(points), out)
    temps = [p[2] for p in points]
    if not demo:
        os.makedirs(os.path.dirname(SUMMARY), exist_ok=True)
        with open(SUMMARY + ".tmp", "w") as f:
            json.dump({"time": time.time(), "stations": len(points),
                       "min": min(temps), "max": max(temps)}, f)
        os.replace(SUMMARY + ".tmp", SUMMARY)
    log(f"{len(points)} stations, {min(temps):.0f}-{max(temps):.0f}F -> {out}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--demo", action="store_true", help="fake stations, no network")
    ap.add_argument("--out", default=DEFAULT_OUT)
    a = ap.parse_args()
    key = "" if a.demo else read_key()
    while not a.demo and not key:
        log(f"no API key: put it in {KEY_FILE} or set SYNOPTIC_API_KEY")
        if a.once:
            sys.exit(1)
        time.sleep(300)
        key = read_key()
    while True:
        try:
            update(key, a.out, a.demo)
            ok = True
        except Exception as e:           # network down, API error, ...: keep the old picture
            log(f"update failed ({type(e).__name__}: {e}); keeping the previous picture")
            ok = False
        if a.once:
            sys.exit(0 if ok else 1)
        time.sleep(REFRESH_S if ok else RETRY_S)


if __name__ == "__main__":
    main()

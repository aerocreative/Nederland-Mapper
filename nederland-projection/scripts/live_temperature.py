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
        live_temperature.py --demo     no network: made-up readings and forecast (for testing)

Also writes the data pictures of the animated wind, snow-and-rain and week-ahead views
(31-33) into bin/data/weather/, see live_weather.py.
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
import live_weather  # noqa: E402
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
FORECAST_S = 60 * 60               # the 7-day forecast (views 31-33): once an hour keeps us under the free limit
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


WEATHER_DIR = "../weather"         # beside layers/: data pictures for the animated views (live_weather.py)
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


def demo_now():
    """Made-up readings at the 64 grid points, in the shape of open_meteo.fetch()."""
    rnd = random.Random(7)
    return [{"lat": la, "lon": lo, "temp_f": 30 + 40 * rnd.random(), "wind_mph": 3 + 25 * rnd.random(),
             "wind_dir": 230 + 60 * rnd.random()} for la, lo in open_meteo.grid_points()]


def demo_forecast():
    """Made-up week in the shape of open_meteo.fetch_forecast(): daily swing, snow on day 2, rain on day 4."""
    t0 = time.mktime(time.strptime(time.strftime("%Y-%m-%d"), "%Y-%m-%d"))
    times = [time.strftime("%Y-%m-%dT%H:00", time.localtime(t0 + h * 3600)) for h in range(168)]
    n = len(open_meteo.grid_points())
    temp = [[25 + 15 * math.sin((h % 24 - 9) / 24 * 2 * math.pi) + 10 * (k % 8) / 8 for k in range(n)] for h in range(168)]
    snow = [[0.3 * (k % 8 < 5) if 30 <= h < 44 else 0.0 for k in range(n)] for h in range(168)]
    rain = [[0.05 if 80 <= h < 90 else 0.0 for k in range(n)] for h in range(168)]
    days = [{"date": times[d * 24][:10], "max": 40.0, "min": 12.0, "snow": 4.0 if d == 1 else 0.0,
             "rain": 0.5 if d == 3 else 0.0, "rise": times[d * 24][:10] + "T07:10",
             "set": times[d * 24][:10] + "T16:35"} for d in range(7)]
    return {"time": times, "temp": temp, "rain": rain, "snow": snow, "days": days}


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


_forecast = {"data": None, "at": -1e9}


def update(out, demo):
    now = demo_now() if demo else open_meteo.fetch()
    points = [(*to_uv(p["lat"], p["lon"]), p["temp_f"]) for p in now]   # u,v in 0..1 across the model (v=0 is north)
    write_atomic(render(points), out)
    temps = [p[2] for p in points]
    extra = {}
    try:                                 # the wind, snow and forecast views never cost us the temperature map
        if time.time() - _forecast["at"] > FORECAST_S:
            _forecast["data"] = demo_forecast() if demo else open_meteo.fetch_forecast()
            _forecast["at"] = time.time()
        weather_dir = os.path.normpath(os.path.join(os.path.dirname(out), WEATHER_DIR))
        live_weather.write(weather_dir, [p[:2] for p in points], RADIUS, now, _forecast["data"])
        extra = live_weather.summary(now, _forecast["data"])
    except Exception as e:
        log(f"weather views not updated ({type(e).__name__}: {e})")
        _forecast["at"] = min(_forecast["at"], time.time() - FORECAST_S + RETRY_S * 10)   # try the forecast again in 10 min
    if not demo:
        os.makedirs(os.path.dirname(SUMMARY), exist_ok=True)
        with open(SUMMARY + ".tmp", "w") as f:
            json.dump({"time": time.time(), "points": len(points),
                       "min": min(temps), "max": max(temps), **extra}, f)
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

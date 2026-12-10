"""Data pictures for the animated weather views (31 wind, 32 snow and rain, 33 the week ahead).

live_temperature.py calls write() after each update. The mapper's WeatherAnim
(NederlandMapper/src/WeatherAnim.cpp) reads the pictures from bin/data/weather/ and
draws the motion on the GPU, so the Pi only does this sum once per update:

  now.png    32 x 32 RGBA, the area of the model:
             R, G = wind toward the east and toward the south, 128 + 2 per mph
             B = rain, 1275 per in/h (0.2 in/h = 255); A = snowfall, 255 per in/h
  week.png   256 x 256 RGBA: 16 x 16 tiles of 16 x 16, one per forecast hour, row by row
             R = temperature, (F + 30) * 1.7 (-30 to 120F); G, B = rain and snowfall as above
             A = daylight, 255 by day down to 115 at night (the p5 sketch's 45 %)
  weather.txt  "week_hours N" and "week_start H" (the hour for now); written last, so the
             mapper reloads once both pictures are complete.

The 64 points are blended exactly as on the temperature map (Gaussian, live_temperature.RADIUS).
"""
import math
import os
import time

from PIL import Image

NOW_N = 32
TILE, TILES = 16, 16                 # week.png: TILES x TILES tiles of TILE x TILE pixels
NIGHT = 0.45
TWILIGHT_MIN = 60


def weights(uvs, n, radius):
    """For each pixel of an n x n grid (row by row): the normalised Gaussian weight of every point."""
    k = -0.5 / radius ** 2
    out = []
    for j in range(n):
        v = (j + 0.5) / n
        for i in range(n):
            u = (i + 0.5) / n
            w = [math.exp(k * ((u - pu) ** 2 + (v - pv) ** 2)) for pu, pv in uvs]
            s = sum(w)
            out.append([x / s for x in w])
    return out


def blend(ws, values):
    return [sum(w * x for w, x in zip(wp, values)) for wp in ws]


def byte(x):
    return max(0, min(255, int(round(x))))


def wind_xy(speed, frm):
    """(toward east, toward south) in mph from speed and the direction it blows FROM."""
    a = math.radians(frm)
    return -speed * math.sin(a), speed * math.cos(a)


def minutes(stamp):
    """'2026-12-09T14:00' -> minutes since the epoch, local wall-clock time (only differences matter)."""
    return time.mktime(time.strptime(stamp, "%Y-%m-%dT%H:%M")) / 60


def daylight(stamp, day):
    """1 by day, NIGHT at night, a 60-minute ramp centred on sunrise and sunset (as the p5 sketch)."""
    t = minutes(stamp)
    ramp = lambda x: min(max(x / TWILIGHT_MIN + 0.5, 0.0), 1.0)  # noqa: E731
    return NIGHT + (1 - NIGHT) * ramp(t - minutes(day["rise"])) * ramp(minutes(day["set"]) - t)


def current_hour(times):
    """Index of the forecast hour that holds now (local time), 0 if none does."""
    stamp = time.strftime("%Y-%m-%dT%H:00")
    return times.index(stamp) if stamp in times else 0


def save_atomic(img, path):
    tmp = os.path.join(os.path.dirname(path), "." + os.path.basename(path) + ".tmp")
    img.save(tmp, "PNG")
    os.replace(tmp, path)


def write(out_dir, uvs, radius, now, forecast):
    """now: [{"wind_mph", "wind_dir"} per point]. forecast: open_meteo.fetch_forecast() or None."""
    os.makedirs(out_dir, exist_ok=True)
    start = current_hour(forecast["time"]) if forecast else 0
    ws = weights(uvs, NOW_N, radius)
    xy = [wind_xy(p["wind_mph"], p["wind_dir"]) for p in now]
    zero = [0.0] * len(uvs)
    rain = forecast["rain"][start] if forecast else zero
    snow = forecast["snow"][start] if forecast else zero
    chans = [blend(ws, [x for x, _ in xy]), blend(ws, [y for _, y in xy]), blend(ws, rain), blend(ws, snow)]
    img = Image.new("RGBA", (NOW_N, NOW_N))
    img.putdata([(byte(128 + 2 * vx), byte(128 + 2 * vy), byte(1275 * r), byte(255 * s))
                 for vx, vy, r, s in zip(*chans)])
    save_atomic(img, os.path.join(out_dir, "now.png"))
    hours = 0
    if forecast:
        hours = min(len(forecast["time"]), TILES * TILES)
        ws = weights(uvs, TILE, radius)
        days = {d["date"]: d for d in forecast["days"]}
        week = Image.new("RGBA", (TILE * TILES, TILE * TILES))
        for h in range(hours):
            stamp = forecast["time"][h]
            light = byte(255 * daylight(stamp, days[stamp[:10]])) if stamp[:10] in days else 255
            tile = Image.new("RGBA", (TILE, TILE))
            tile.putdata([(byte((t + 30) * 1.7), byte(1275 * r), byte(255 * s), light)
                          for t, r, s in zip(blend(ws, forecast["temp"][h]), blend(ws, forecast["rain"][h]),
                                             blend(ws, forecast["snow"][h]))])
            week.paste(tile, ((h % TILES) * TILE, (h // TILES) * TILE))
        save_atomic(week, os.path.join(out_dir, "week.png"))
    with open(os.path.join(out_dir, ".weather.txt.tmp"), "w") as f:
        f.write(f"# written by scripts/live_weather.py {time.strftime('%Y-%m-%d %H:%M')}\n"
                f"week_hours {hours}\nweek_start {start}\n")
    os.replace(os.path.join(out_dir, ".weather.txt.tmp"), os.path.join(out_dir, "weather.txt"))


def summary(now, forecast):
    """Numbers for the touchscreen slides (stored in live_temperature.json).

    wind "from": 0 north, 1 northeast ... 7 northwest, or None when no direction leads: the average
    wind over the map is under 1 mph or under half the average speed (calm, or blowing different ways).
    """
    n = len(now)
    ex = sum(wind_xy(p["wind_mph"], p["wind_dir"])[0] for p in now) / n
    ey = sum(wind_xy(p["wind_mph"], p["wind_dir"])[1] for p in now) / n
    frm = (math.degrees(math.atan2(-ex, ey)) + 360) % 360    # inverse of wind_xy: where it blows from
    speeds = [p["wind_mph"] for p in now]
    out = {"wind": {"min": min(speeds), "max": max(speeds),
                    "from": int((frm + 22.5) // 45) % 8 if math.hypot(ex, ey) >= max(1, sum(speeds) / n / 2) else None}}
    if forecast:
        h = current_hour(forecast["time"])
        out["precip"] = {"snow_share": sum(s > 0.005 for s in forecast["snow"][h]) / len(forecast["snow"][h]),
                         "rain_share": sum(r > 0.005 for r in forecast["rain"][h]) / len(forecast["rain"][h])}
        out["week"] = [{k: d[k] for k in ("date", "max", "min", "snow", "rain")} for d in forecast["days"]]
    return out


def _selftest():
    vx, vy = wind_xy(10, 270)                     # from the west: blows toward the east
    assert abs(vx - 10) < 1e-9 and abs(vy) < 1e-9
    now = [{"wind_mph": 10, "wind_dir": 270}] * 4
    assert summary(now, None)["wind"]["from"] == 6                    # west
    calm = [{"wind_mph": 5, "wind_dir": 90}, {"wind_mph": 5, "wind_dir": 270}]
    assert summary(calm, None)["wind"]["from"] is None
    mixed = [{"wind_mph": 20, "wind_dir": 270}] * 3 + [{"wind_mph": 20, "wind_dir": 90}] * 2
    assert summary(mixed, None)["wind"]["from"] is None              # 4 mph net out of 20 mph winds
    uvs = [(0.25, 0.25), (0.75, 0.25), (0.25, 0.75), (0.75, 0.75)]
    assert all(abs(sum(w) - 1) < 1e-9 for w in weights(uvs, 4, 0.12))
    day = {"rise": "2026-12-09T07:10", "set": "2026-12-09T16:35"}
    assert daylight("2026-12-09T12:00", day) == 1 and daylight("2026-12-09T23:00", day) == NIGHT
    print("live_weather selftest ok")


if __name__ == "__main__":
    _selftest()

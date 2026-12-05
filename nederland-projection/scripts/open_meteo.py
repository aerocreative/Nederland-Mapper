"""Open-Meteo source for live_temperature.py (replaces the Synoptic fetch).

Same data as p5/weather_open_meteo.js: the GFS endpoint (NOAA GFS plus a high-resolution US model,
HRRR, which Open-Meteo is replacing with RRFS; the 15-minute values are refreshed about hourly),
current temperature_2m and 10 m wind, on an 8 x 8 grid of points spread evenly
in Web Mercator over the model footprint. One request, no API key.
Free API terms: non-commercial use, under 10,000 calls a day, credit Open-Meteo (CC BY 4.0).

    python3 open_meteo.py            print one live fetch
    python3 open_meteo.py --selftest grid check, no network
"""
import json
import math
import sys
import urllib.request

# Footprint: same numbers as MODEL_W/E/S/N in live_temperature.py and nederland-map-spec.md.
MODEL_W, MODEL_E = -105.721638, -105.438429
MODEL_S, MODEL_N = 39.881027, 40.098657
GRID = 8
R_EARTH = 6378137.0
URL = "https://api.open-meteo.com/v1/gfs"


def _merc_y(lat):
    return R_EARTH * math.log(math.tan(math.pi / 4 + lat * math.pi / 360))


def _lat(y):
    return (2 * math.atan(math.exp(y / R_EARTH)) - math.pi / 2) * 180 / math.pi


def grid_points(w=MODEL_W, e=MODEL_E, s=MODEL_S, n=MODEL_N, g=GRID):
    """Cell centres, row by row from the north-west corner, like the p5 sketch."""
    yn, ys = _merc_y(n), _merc_y(s)
    return [(_lat(yn - (j + 0.5) / g * (yn - ys)), w + (i + 0.5) / g * (e - w))
            for j in range(g) for i in range(g)]


def fetch(timeout=20):
    """Return [{"lat", "lon", "temp_f", "wind_mph", "wind_dir"}, ...], one per grid point.

    Raises on any network or API problem, so the caller keeps the old picture
    and retries, exactly as it did with Synoptic.
    """
    pts = grid_points()
    q = ("?latitude=" + ",".join(f"{la:.5f}" for la, _ in pts)
         + "&longitude=" + ",".join(f"{lo:.5f}" for _, lo in pts)
         + "&current=temperature_2m,wind_speed_10m,wind_direction_10m"
         + "&temperature_unit=fahrenheit&wind_speed_unit=mph")
    req = urllib.request.Request(URL + q, headers={"User-Agent": "NederlandMapper/1"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.load(r)
    if isinstance(data, dict) and data.get("error"):
        raise RuntimeError("Open-Meteo: %s" % data.get("reason"))
    rows = data if isinstance(data, list) else [data]
    if len(rows) != len(pts):
        raise RuntimeError("Open-Meteo returned %d points, expected %d" % (len(rows), len(pts)))
    out = []
    for (la, lo), row in zip(pts, rows):
        c = row.get("current") or {}
        t = c.get("temperature_2m")
        if not isinstance(t, (int, float)):
            raise RuntimeError("Open-Meteo: no temperature at %.4f, %.4f" % (la, lo))
        out.append({"lat": la, "lon": lo, "temp_f": float(t),
                    "wind_mph": float(c.get("wind_speed_10m") or 0),
                    "wind_dir": float(c.get("wind_direction_10m") or 0)})
    return out


def _selftest():
    pts = grid_points()
    assert len(pts) == GRID * GRID
    assert all(MODEL_S < la < MODEL_N and MODEL_W < lo < MODEL_E for la, lo in pts)
    assert pts[0][0] > pts[-1][0] and pts[0][1] < pts[-1][1]  # first point is north-west
    # rows are evenly spaced in Mercator, so equal pixel steps on the 720-px picture
    ys = [_merc_y(pts[j * GRID][0]) for j in range(GRID)]
    steps = [a - b for a, b in zip(ys, ys[1:])]
    assert max(steps) - min(steps) < 1e-6
    print("selftest ok")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        _selftest()
    else:
        for p in fetch():
            print("%.4f %.4f %5.1f°F %4.1f mph %3.0f°" % (p["lat"], p["lon"], p["temp_f"], p["wind_mph"], p["wind_dir"]))

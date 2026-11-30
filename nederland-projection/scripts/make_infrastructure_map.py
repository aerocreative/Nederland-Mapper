#!/usr/bin/env python3
"""Draws the layer 4 picture (Nederland Infrastructure) from OpenStreetMap data.

    python3 scripts/make_infrastructure_map.py            # writes into the Desktop "4 ..." folder
    python3 scripts/make_infrastructure_map.py --out FILE # test file
    python3 scripts/make_infrastructure_map.py --fetch    # download the data again first
    python3 scripts/make_infrastructure_map.py --all      # the full picture AND the four slide pictures (V2)
    python3 scripts/make_infrastructure_map.py --view roads --out FILE   # one slide picture

V2: every slide of the touchscreen topic projects its own, simpler picture
(mapper views 17-20, see VIEWS below); the full picture stays view 4.

The picture covers exactly the model's footprint (same MODEL_W/E/S/N and Web
Mercator mapping as live_temperature.py), 1280 x 720, on black: a projector can
only add light, so everything that is not infrastructure stays dark. The
picture carries no words; its key is on the touchscreen (the "key" lists of topic 4 in
controller/exhibit_content.py - keep the colours below and those lists the same).

Data: map-data/osm_infrastructure.json and osm_buildings.json in the project
(c) OpenStreetMap contributors, ODbL. PIL only, no numpy.
"""
import argparse
import json
import math
import os
import sys
import time
import urllib.parse
import urllib.request

from PIL import Image, ImageDraw

MODEL_W, MODEL_E = -105.721638, -105.438429
MODEL_S, MODEL_N = 39.881027, 40.098657
OUT_W, OUT_H = 1280, 720
SS = 3                                   # supersampling for smooth lines

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(PROJECT_DIR, "map-data")
MAIN_FILE = os.path.join(DATA_DIR, "osm_infrastructure.json")
BUILDINGS_FILE = os.path.join(DATA_DIR, "osm_buildings.json")
DEFAULT_OUT = os.path.expanduser(
    "~/Desktop/Nederland Layer Images/4 Nederland Infrastructure/4_infrastructure.png")

# Colours (also used by the "key" lists of topic 4 in controller/exhibit_content.py).
C_HIGHWAY = (255, 210, 30)       # state highways
C_ROAD = (255, 255, 255)         # other public roads
C_DRIVE = (150, 150, 150)        # driveways and private roads
C_DIRT = (205, 130, 60)          # dirt and four-wheel-drive roads
C_RAIL = (255, 60, 200)          # railroad (dashed in the tunnel)
C_POWER = (120, 255, 80)         # power lines, substations
C_WATER = (45, 110, 255)         # reservoirs
C_PIPE = (60, 205, 255)          # dams, water pipelines, treatment plant
C_LIFT = (185, 140, 255)         # ski lifts
C_HOME = (255, 170, 90)          # buildings
C_FIRE = (255, 45, 45)           # fire stations
C_CIVIC = (255, 255, 255)        # schools, town hall, library, post office

C_CONTEXT = (95, 85, 40)         # highways drawn dim, for orientation, on slides about something else

# Slide pictures: name -> (mapper view, Desktop folder, what is drawn).
# Parts: reservoir buildings drive dirt road highway highway_dim lift pipe power rail dam
#        fire civic power_site water_site tower
VIEWS = {
    "roads": (17, "17 Infrastructure - Roads", {"highway", "road"}),
    "homes": (18, "18 Infrastructure - Homes and Fire", {"buildings", "fire", "highway_dim"}),
    "water_power": (19, "19 Infrastructure - Water and Power",
                    {"reservoir", "dam", "pipe", "water_site", "power", "power_site", "highway_dim"}),
    "rail": (20, "20 Infrastructure - Railroad", {"rail", "highway_dim"}),
}

BBOX = f"{MODEL_S},{MODEL_W},{MODEL_N},{MODEL_E}"
QUERY_MAIN = f"""[out:json][timeout:120][bbox:{BBOX}];
(
  way[highway~"^(motorway|trunk|primary|secondary|tertiary|unclassified|residential|service|track|living_street|road)$"];
  way[railway~"^(rail|narrow_gauge)$"];
  way[power~"^(line|minor_line)$"];
  nwr[power~"^(substation|plant|generator)$"];
  way[aerialway];
  way[man_made=pipeline];
  nwr[waterway=dam];
  nwr[man_made~"^(water_works|wastewater_plant|water_tower|storage_tank|tower|mast|communications_tower)$"];
  nwr[amenity~"^(fire_station|school|library|townhall|police|post_office|clinic|hospital|community_centre|bus_station)$"];
  node[highway=bus_stop];
  nwr[natural=water][name];
  way[waterway~"^(canal|ditch)$"];
  nwr[place~"^(town|village|hamlet|locality)$"];
  nwr[landuse=winter_sports];
);
out tags geom qt;"""
QUERY_BUILDINGS = f"[out:json][timeout:120][bbox:{BBOX}];nwr[building];out center qt;"
SERVERS = ["https://overpass-api.de/api/interpreter",
           "https://overpass.private.coffee/api/interpreter",
           "https://maps.mail.ru/osm/tools/overpass/api/interpreter"]


def fetch(query, out):
    for url in SERVERS * 3:
        try:
            req = urllib.request.Request(url, data=urllib.parse.urlencode({"data": query}).encode(),
                                         headers={"User-Agent": "map-layer-generator/1.0"})
            raw = urllib.request.urlopen(req, timeout=150).read()
            n = len(json.loads(raw)["elements"])
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with open(out, "wb") as f:
                f.write(raw)
            print(f"downloaded {n} map objects -> {out}")
            return True
        except Exception as e:                      # try the next server
            print(f"download failed ({url}): {e!r}", file=sys.stderr)
            time.sleep(5)
    return False


def merc_y(lat):
    return math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))


_MN, _MS = merc_y(MODEL_N), merc_y(MODEL_S)


def xy(lat, lon):
    """Supersampled pixel position of a place on the model."""
    return ((lon - MODEL_W) / (MODEL_E - MODEL_W) * OUT_W * SS,
            (_MN - merc_y(lat)) / (_MN - _MS) * OUT_H * SS)


def geom(el):
    """List of point lists (one per way) of an element; [] for a node."""
    if el["type"] == "way" and "geometry" in el:
        return [[xy(p["lat"], p["lon"]) for p in el["geometry"]]]
    if el["type"] == "relation":
        return [[xy(p["lat"], p["lon"]) for p in m["geometry"]]
                for m in el.get("members", []) if m.get("type") == "way" and m.get("geometry")
                and m.get("role") != "inner"]
    return []


def centre(el):
    if el["type"] == "node":
        return xy(el["lat"], el["lon"])
    if "center" in el:
        return xy(el["center"]["lat"], el["center"]["lon"])
    pts = [p for g in geom(el) for p in g]
    if not pts:
        return None
    return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))


def line(d, pts, color, width):
    if len(pts) >= 2:
        w = max(1, int(round(width * SS)))
        d.line(pts, fill=color, width=w, joint="curve")
        if w >= 4:                                   # round the ends
            r = w / 2
            for x, y in (pts[0], pts[-1]):
                d.ellipse((x - r, y - r, x + r, y + r), fill=color)


def dashed(d, pts, color, width, on, off):
    """Dashed polyline; on/off in output pixels."""
    on, off = on * SS, off * SS
    w = max(1, int(round(width * SS)))
    pos, draw_on = 0.0, True
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        seg = math.hypot(x1 - x0, y1 - y0)
        t = 0.0
        while t < seg:
            left = (on if draw_on else off) - pos
            step = min(left, seg - t)
            if draw_on:
                a, b = t / seg, (t + step) / seg
                d.line((x0 + (x1 - x0) * a, y0 + (y1 - y0) * a,
                        x0 + (x1 - x0) * b, y0 + (y1 - y0) * b), fill=color, width=w)
            t += step
            pos += step
            if pos >= (on if draw_on else off) - 1e-6:
                pos, draw_on = 0.0, not draw_on


def dot(d, p, r, fill, ring=None, shape="circle"):
    x, y = p
    r *= SS
    box = (x - r, y - r, x + r, y + r)
    if ring:
        o = r + 2.2 * SS
        obox = (x - o, y - o, x + o, y + o)
        (d.ellipse if shape == "circle" else d.rectangle)(obox, fill=(0, 0, 0))
        o = r + 1.2 * SS
        obox = (x - o, y - o, x + o, y + o)
        (d.ellipse if shape == "circle" else d.rectangle)(obox, fill=ring)
    (d.ellipse if shape == "circle" else d.rectangle)(box, fill=fill)


def render(out, parts=None):
    """parts = None draws everything (view 4); else only the named parts (see VIEWS)."""
    on = lambda name: parts is None or name in parts
    with open(MAIN_FILE) as f:
        els = json.load(f)["elements"]
    buildings = []
    if os.path.exists(BUILDINGS_FILE):
        with open(BUILDINGS_FILE) as f:
            buildings = json.load(f)["elements"]

    img = Image.new("RGB", (OUT_W * SS, OUT_H * SS), (0, 0, 0))
    d = ImageDraw.Draw(img)
    T = lambda e: e.get("tags", {})

    # 1. Reservoirs (lakes held by a dam). Natural lakes are not infrastructure.
    for e in els:
        t = T(e)
        if on("reservoir") and t.get("natural") == "water" and t.get("water") == "reservoir":
            for g in geom(e):
                if len(g) >= 3:
                    d.polygon(g, fill=C_WATER)

    # 2. Buildings: one small dot each, so the spread of homes into the forest shows.
    for e in buildings if on("buildings") else []:
        p = centre(e)
        if p:
            r = (1.0 if parts is None else 1.4) * SS
            d.rectangle((p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=C_HOME)

    # 3. Roads, least important first so the highways end up on top.
    roads = {"drive": [], "dirt": [], "road": [], "highway": []}
    for e in els:
        hw = T(e).get("highway")
        if e["type"] != "way" or not hw or hw == "bus_stop":
            continue
        kind = ("highway" if hw in ("motorway", "trunk", "primary") else
                "dirt" if hw == "track" else
                "drive" if hw == "service" else "road")
        roads[kind] += geom(e)
    for g in roads["drive"] if on("drive") else []:
        line(d, g, C_DRIVE, 0.8)
    for g in roads["dirt"] if on("dirt") else []:
        line(d, g, C_DIRT, 1.3)
    for g in roads["road"] if on("road") else []:
        line(d, g, C_ROAD, 1.8)
    if parts is not None and "highway_dim" in parts:
        for g in roads["highway"]:
            line(d, g, C_CONTEXT, 3.0)

    # 4. Ski lifts, water pipelines, power lines.
    for e in els:
        t = T(e)
        for g in geom(e):
            if t.get("aerialway"):
                if on("lift"):
                    line(d, g, C_LIFT, 2.0)
            elif t.get("man_made") == "pipeline":
                if on("pipe"):
                    dashed(d, g, C_PIPE, 2.6, 7, 4)
            elif t.get("power") == "line":
                if on("power"):
                    line(d, g, C_POWER, 2.4)
            elif t.get("power") == "minor_line":
                if on("power"):
                    line(d, g, C_POWER, 1.4)

    # 5. Highways with a dark edge, then the railroad on top (dashed underground).
    for g in roads["highway"] if on("highway") else []:
        line(d, g, (0, 0, 0), 6.5)
    for g in roads["highway"] if on("highway") else []:
        line(d, g, C_HIGHWAY, 4.2)
    for e in els if on("rail") else []:
        t = T(e)
        if t.get("railway") in ("rail", "narrow_gauge"):
            for g in geom(e):
                if t.get("tunnel") == "yes":
                    dashed(d, g, C_RAIL, 3.4, 9, 6)
                else:
                    line(d, g, (0, 0, 0), 5.4)
                    line(d, g, C_RAIL, 3.4)

    # 6. Dams: a thick bar along the dam (or a dot where only a point is mapped).
    for e in els if on("dam") else []:
        if T(e).get("waterway") == "dam":
            gs = geom(e)
            if gs:
                for g in gs:
                    line(d, g, C_PIPE, 4.5)
            elif centre(e):
                dot(d, centre(e), 3.2, C_PIPE)

    # 7. Places: fire stations, schools and civic buildings, power and water plants, towers.
    for e in els:
        t, p = T(e), centre(e)
        if not p:
            continue
        am = t.get("amenity")
        if am == "fire_station":
            if on("fire"):
                dot(d, p, 5.0, C_FIRE, ring=(255, 255, 255))
        elif am in ("school", "library", "townhall", "post_office", "community_centre", "police",
                    "clinic", "hospital"):
            if on("civic"):
                dot(d, p, 3.6, C_CIVIC, ring=C_FIRE and (0, 0, 0), shape="square")
        elif t.get("power") in ("substation", "plant"):
            if on("power_site"):
                dot(d, p, 4.2, C_POWER, ring=(255, 255, 255), shape="square")
        elif t.get("man_made") in ("wastewater_plant", "water_works"):
            if on("water_site"):
                dot(d, p, 4.2, C_PIPE, ring=(255, 255, 255), shape="square")
        elif t.get("man_made") in ("tower", "mast", "communications_tower"):
            if on("tower"):
                dot(d, p, 3.4, C_POWER, ring=(255, 255, 255))

    final = img.resize((OUT_W, OUT_H), Image.LANCZOS)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    tmp = os.path.join(os.path.dirname(os.path.abspath(out)), "." + os.path.basename(out) + ".tmp.png")
    final.save(tmp, optimize=True)
    os.replace(tmp, out)                             # the mapper never sees a half-written file
    print(f"wrote {out}  ({len(els)} map objects, {len(buildings)} buildings)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", help="output file (default: the view's Desktop folder)")
    ap.add_argument("--view", choices=sorted(VIEWS), help="draw one slide picture instead of the full one")
    ap.add_argument("--all", action="store_true", help="draw the full picture and every slide picture")
    ap.add_argument("--fetch", action="store_true", help="download fresh OpenStreetMap data first")
    a = ap.parse_args()
    if a.fetch or not os.path.exists(MAIN_FILE):
        if not fetch(QUERY_MAIN, MAIN_FILE) and not os.path.exists(MAIN_FILE):
            sys.exit("no map data and the download failed")
    if a.fetch or not os.path.exists(BUILDINGS_FILE):
        fetch(QUERY_BUILDINGS, BUILDINGS_FILE)       # optional: the map works without it
    images = os.path.dirname(os.path.dirname(DEFAULT_OUT))

    def view_file(name):
        view, folder, _parts = VIEWS[name]
        return os.path.join(images, folder, f"{view}_infrastructure_{name}.png")

    if a.all:
        render(DEFAULT_OUT)
        for name in VIEWS:
            render(view_file(name), VIEWS[name][2])
    elif a.view:
        render(a.out or view_file(a.view), VIEWS[a.view][2])
    else:
        render(a.out or DEFAULT_OUT)


if __name__ == "__main__":
    main()

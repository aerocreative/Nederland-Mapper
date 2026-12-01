#!/usr/bin/env python3
"""Animations of the touchscreen slides' projected pictures (views 1, 2, 7-9, 11-23).

Each animation builds up the slide's existing still (layer-images/<view> .../*.png)
and ends on it exactly, then holds. Nothing new is drawn: every frame is a blend of
the still and a "base" picture (black, or a dimmed copy of a real picture), with a
start time per pixel. Motion only reveals parts in the order or direction the slide
text gives (uphill, downhill, summer to winter, out of town).

    python3 animations/make_slide_animations.py               # all views
    python3 animations/make_slide_animations.py --only 15 16  # some views
    python3 animations/make_slide_animations.py --frames-only # skip ffmpeg

Writes animations/<view>_<name>/frames/0000.png ... and loop.mp4, then checks the
output and prints PASS/FAIL lines (exit 1 on any FAIL).
Needs Python 3, Pillow, numpy and ffmpeg/ffprobe. No network.
"""
import argparse
import glob
import math
import os
import subprocess
import sys
import time

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "nederland-projection", "scripts"))
from make_story_pictures import FOLIAGE, GLACIERS, ZONES, to_px  # noqa: E402

OUT = os.path.join(ROOT, "animations")
W, H, FPS = 1280, 720, 30
HOLD = 1.5               # seconds on the finished still at the end
LIT = 8                  # a channel above this counts as light
MARKER = (944, 417)      # "You are here", drawn live by the mapper
TOWN = (950, 450)        # Nederland town centre in the picture (map spec)
BARKER = (1030, 440)     # Barker Reservoir in the picture (map spec)


# ---- pictures and masks ------------------------------------------------------

def still(view):
    folder = [d for d in glob.glob(os.path.join(ROOT, "layer-images", f"{view} *")) if os.path.isdir(d)]
    files = [f for f in glob.glob(os.path.join(folder[0], "*")) if f.lower().endswith((".png", ".jpg"))]
    im = Image.open(max(files, key=os.path.getmtime)).convert("RGB")
    assert im.size == (W, H), (view, im.size)
    return np.asarray(im).astype(np.float32)


def lit(img):
    return img.max(axis=2) > LIT


def nearest(img, palette):
    """Index of the nearest palette colour for every pixel."""
    pal = np.array(palette, np.float32)
    d = ((img[:, :, None, :] - pal[None, None]) ** 2).sum(axis=3)
    return d.argmin(axis=2)


def dilate(mask, n=1):
    m = mask.copy()
    for _ in range(n):
        g = m.copy()
        g[1:] |= m[:-1]; g[:-1] |= m[1:]; g[:, 1:] |= m[:, :-1]; g[:, :-1] |= m[:, 1:]
        g[1:, 1:] |= m[:-1, :-1]; g[:-1, :-1] |= m[1:, 1:]; g[1:, :-1] |= m[:-1, 1:]; g[:-1, 1:] |= m[1:, :-1]
        m = g
    return m


def geodesic(mask, seeds):
    """Steps from the seeds, moving only through mask (8-connected). inf = unreached."""
    dist = np.full(mask.shape, np.inf, np.float32)
    front = seeds & mask
    seen = front.copy()
    dist[front] = 0
    step = 0
    while front.any():
        step += 1
        front = dilate(front) & mask & ~seen
        dist[front] = step
        seen |= front
    return dist


def mostly(mask, r=6, share=0.35):
    """Pixels where at least `share` of the (2r+1) square around them is mask."""
    from PIL import ImageFilter
    m = Image.fromarray(mask.astype(np.uint8) * 255).filter(ImageFilter.BoxBlur(r))
    return np.asarray(m) >= share * 255


def disc(center, r):
    yy, xx = np.mgrid[0:H, 0:W]
    return (xx - center[0]) ** 2 + ((yy - center[1]) * 1.78) ** 2 <= r * r   # round on the model


# ---- timing: every pixel gets a start time and a fade length -----------------

class Plan:
    def __init__(self, img, base=None):
        self.img, self.base = img, np.zeros_like(img) if base is None else base
        self.t0 = np.zeros((H, W), np.float32)
        self.dur = np.full((H, W), 0.6, np.float32)
        self.todo = lit(img) | lit(self.base)   # pixels nobody has timed yet
        self.pre = []                            # (mask, colour, t0, t1) laid on the base first

    def under(self, top, grounds, check=True):
        """A part drawn on top of an area (hatch, stripes) shows that area until its own turn, so it
        does not open dark holes. Only where the still shows mostly that area around the part.
        grounds: (mask, colour, t0, t1) of the areas it can lie on. check=False: the data says the
        part lies inside the area everywhere (elk gathering areas are part of the summer range)."""
        for mask, color, t0, t1 in grounds:
            m = top & (mostly(mask) if check else True)
            self.pre.append((m, np.array(color, np.float32), t0, t1))
            top = top & ~m

    def fade(self, mask, t0, t1):
        m = mask & self.todo
        self.t0[m], self.dur[m] = t0, t1 - t0
        self.todo &= ~m

    def sweep(self, mask, seeds, t0, t1, bridge=2, reverse=False, tail=0.45):
        """Light runs along mask away from the seeds (towards them if reverse)."""
        m = mask & self.todo
        path = dilate(m, bridge)                 # bridges dashes and anti-aliased gaps
        dist = geodesic(path, dilate(seeds, 1) & path)
        reached = m & np.isfinite(dist)
        frac = np.zeros_like(dist)
        if reached.any():
            frac[reached] = dist[reached] / max(dist[reached].max(), 1)
        if reverse:
            frac = 1 - frac
        self.t0[reached] = t0 + frac[reached] * (t1 - t0 - tail)
        self.dur[reached] = tail
        self.todo &= ~reached
        self.fade(m & ~reached, t1 - 0.8, t1)    # pieces the light cannot reach

    def rest(self, t0, t1):
        self.fade(self.todo, t0, t1)

    def length(self):
        return float((self.t0 + self.dur).max()) + HOLD

    def base_at(self, t):
        b = self.base.copy()
        for mask, color, t0, t1 in self.pre:
            a = float(ease((t - t0) / (t1 - t0)))
            b[mask] = b[mask] * (1 - a) + color * a
        return b


# ---- one plan per view -------------------------------------------------------

def foliage_classes():
    names = list(FOLIAGE)
    return names, nearest(still(1), [FOLIAGE[n] for n in names])


def climb(p, names, idx, groups, t, step=0.9, fade=1.2):
    for g in groups:
        p.fade(np.isin(idx, [names.index(n) for n in g]), t, t + fade)
        t += step
    return t


def v1():
    img = still(1)
    names, idx = foliage_classes()
    p = Plan(img)
    t = climb(p, names, idx, [("ponderosa", "mixed_conifer"), ("lodgepole", "aspen"), ("spruce_fir",),
                              ("limber",), ("tundra",), ("rock", "snow")], 0.3)
    p.rest(t, t + 1.2)
    return p, ("Plant cover lights up band by band in the order the slides climb: canyon and town "
               "trees, lodgepole and aspen, spruce-fir, limber pine, tundra, then rock and snow. "
               "Shrub, meadow, willow and water have no single place in that order, so they come in last.")


def zone(view, groups, why):
    img = still(view)
    names, idx = foliage_classes()
    lit_zone = np.isin(idx, [names.index(n) for n in ZONES[view]])
    base = img.copy()
    base[lit_zone] *= 0.16                     # the same dimming the still uses for the other zones
    p = Plan(img, base)
    climb(p, names, idx, groups, 0.5, step=1.0, fade=1.4)
    p.rest(0, 0.01)                            # everything else is already at its final level
    return p, why


def water_classes(img):
    #  0 black, 1 drainage fill, 2 streams to Barker, 3 lakes, 4 other creeks, 5 pale (outline, ice, meltwater)
    return nearest(img, [(0, 0, 0), (0, 38, 58), (0, 215, 255), (0, 150, 255), (40, 95, 170), (170, 245, 250)])


def barker_seeds(idx):
    return (idx == 3) & disc(BARKER, 70)


def v2():
    img = still(2)
    idx = water_classes(img)
    p = Plan(img)
    p.fade((idx == 1) | (idx == 5), 0.2, 1.4)
    p.sweep(idx == 2, barker_seeds(idx), 1.2, 4.4, reverse=True)
    p.fade(idx == 4, 2.6, 4.2)
    p.rest(4.0, 5.0)
    return p, ("The Barker drainage, the outline and the ice come up first. Light then runs down every "
               "stream that feeds Barker, from its far ends to the reservoir. The other creeks fade in "
               "without a direction (the picture does not say which way they flow), then the lakes.")


def v11():
    img = still(11)
    p = Plan(img)
    pts = [to_px(lat, lon) for lat, lon in GLACIERS.values()]
    yy, xx = np.mgrid[0:H, 0:W]
    owner = np.argmin([(xx - x) ** 2 + ((yy - y) * 1.78) ** 2 for x, y in pts], axis=0)
    for i in range(len(pts)):
        p.fade(owner == i, 0.4 + 0.6 * i, 1.6 + 0.6 * i)
    return p, ("The five glaciers appear one at a time, so the count on the slide is easy to follow. "
               "The order (as listed in make_story_pictures.py) carries no meaning.")


def v12():
    img = still(12)
    pts = [to_px(lat, lon) for lat, lon in GLACIERS.values()]
    ice = np.zeros((H, W), bool)
    for c in pts:
        ice |= disc(c, 20)
    pale = img.min(axis=2) > 110
    p = Plan(img)
    p.fade(ice, 0.2, 1.2)
    p.sweep(pale, ice, 1.2, 4.4, bridge=6)
    p.rest(3.8, 5.2)
    return p, ("The glaciers come up, then light runs along the dotted meltwater paths away from the "
               "ice, which is downhill. The creeks fill in last.")


def v13():
    img = still(13)
    idx = water_classes(img)
    p = Plan(img)
    p.fade((idx == 1) | (idx == 5), 0.2, 1.4)
    p.sweep(idx == 2, barker_seeds(idx), 1.2, 4.4, reverse=True)
    p.rest(3.9, 5.0)
    return p, ("The land that drains to Barker and its outline appear, then light runs down the streams "
               "from their far ends to the reservoir, and the reservoir lights last.")


def elk_parts(img):
    return {k: (np.abs(img - c).sum(axis=2) < 30) for k, c in
            {"summer": (30, 105, 45), "conc": (60, 190, 80), "calving": (255, 80, 195),
             "winter": (40, 90, 225), "wconc": (80, 210, 255),
             "dsummer": (14, 50, 22), "dwinter": (16, 36, 92),
             "route": (255, 225, 0), "cross": (255, 45, 45)}.items()}


def v14():
    img = still(14)
    e = elk_parts(img)
    p = Plan(img)
    p.under(e["conc"], [(e["summer"], (30, 105, 45), 0.2, 1.4)], check=False)
    p.under(e["calving"], [(e["summer"] | e["conc"], (30, 105, 45), 0.2, 1.4)])   # stripes over the range
    p.under(e["calving"], [(e["conc"], (60, 190, 80), 1.4, 2.6)])                  # then over gathering areas
    p.fade(e["summer"], 0.2, 1.4)
    p.fade(e["conc"], 1.4, 2.6)
    p.fade(e["calving"], 2.8, 4.0)
    p.rest(2.8, 4.0)
    return p, ("Summer range first, then the places herds gather, then the calving stripes, the order "
               "the slide reads in.")


def v15():
    img, summer = still(15), still(14)
    e = elk_parts(img)
    p = Plan(img, summer)                      # starts on the summer picture of slide 3.1
    p.fade(e["winter"], 1.0, 3.0)
    p.fade(e["wconc"], 2.4, 3.8)
    p.rest(1.6, 3.6)                           # summer-only ground fades to black
    return p, ("Starts on the summer picture (view 14). The summer ranges fade out while the winter "
               "ranges fill in, so the move down to the blue areas is visible.")


def v16():
    img = still(16)
    e = elk_parts(img)
    routes = e["route"] | e["cross"]
    # Under a route the base shows the range it crosses (the ranges run on under the lines in view 6).
    base = img.copy()
    base[routes] = np.where(dilate(e["dsummer"], 6)[routes][:, None], (14, 50, 22), (16, 36, 92))
    p = Plan(img, base)                        # starts with both ranges dim, no routes
    far_from_winter = ~dilate(e["dwinter"], 60)
    seeds = dilate(routes, 2) & e["dsummer"] & far_from_winter
    p.sweep(routes, seeds, 0.6, 5.0, bridge=3)
    p.rest(0, 0.01)
    return p, ("Opens on both ranges, dim. Light then runs along each yellow route from its summer end "
               "towards the winter range; the red crossings light as the light reaches them.")


def keyed(view, palette, steps, why, on_top=()):
    """Fade the key's colours in, in key order. on_top: key numbers drawn over the earlier areas
    (hatches); until they come in they show the area under them instead of black."""
    img = still(view)
    idx = nearest(img, [(0, 0, 0)] + palette)
    p = Plan(img)
    for k in on_top:
        p.under(idx == k, [(idx == g, palette[g - 1], *steps[g - 1]) for g in range(1, k)])
    for k, (t0, t1) in enumerate(steps, start=1):
        p.fade(idx == k, t0, t1)
    p.rest(steps[-1][0], steps[-1][1])
    return p, why


def context(img):
    """The dim brown roads under views 18-20."""
    r, g, b = img[:, :, 0], img[:, :, 1], img[:, :, 2]
    return lit(img) & (img.max(axis=2) <= 115) & (r >= b) & (g >= b)


def v17():
    img = still(17)
    p = Plan(img)
    roads = lit(img)
    p.sweep(roads, roads & disc(TOWN, 40), 0.3, 5.0, bridge=2, tail=0.5)
    return p, ("Roads draw outward from town along their own lines, in and out of Nederland.")


def v18():
    img = still(18)
    idx = nearest(img, [(0, 0, 0), (255, 170, 90), (255, 45, 45)])
    p = Plan(img)
    p.fade(context(img), 0.2, 1.0)
    p.fade(idx == 1, 1.0, 3.0)
    p.rest(3.0, 4.2)
    return p, ("The roads come up dim, then every building fades in at once (no order: the picture "
               "has no build dates), then the fire stations.")


def v19():
    img = still(19)
    idx = nearest(img, [(0, 0, 0), (45, 110, 255), (60, 205, 255), (120, 255, 80)])
    p = Plan(img)
    p.fade(context(img), 0.2, 1.0)
    p.fade(idx == 1, 1.0, 2.2)
    p.fade(idx == 2, 2.2, 3.4)
    p.rest(3.4, 4.6)
    return p, ("Roads dim, then the reservoir, then the dam and water pipes, then the power lines: "
               "the slide's order (a dam built to make electricity).")


def v20():
    img = still(20)
    p = Plan(img)
    p.fade(context(img), 0.2, 1.0)
    rail = lit(img) & ~context(img)
    xs = np.where(rail.any(axis=0))[0]
    east_end = rail & (np.arange(W)[None, :] >= xs.max() - 6)
    p.sweep(rail, east_end, 1.0, 5.6, bridge=6, tail=0.5)
    return p, ("Roads dim, then light runs along the railroad from the east edge into the Moffat "
               "Tunnel dashes in the west. The direction is a choice; trains run both ways.")


ANIMS = {
    1: ("forest_climb", v1),
    21: ("foliage_town", lambda: zone(21, [("ponderosa",), ("mixed_conifer",), ("lodgepole", "aspen")],
         "Town-level forest brightens: ponderosa (sunny slopes), Douglas-fir (shady), then lodgepole and aspen.")),
    22: ("foliage_high", lambda: zone(22, [("spruce_fir",), ("limber",)],
         "High forest brightens: spruce and fir, then limber pine on the ridges.")),
    23: ("foliage_above", lambda: zone(23, [("tundra",), ("rock",), ("snow",)],
         "Above the trees: tundra, then bare rock, then snow and ice.")),
    2: ("creeks_all", v2),
    11: ("glaciers", v11),
    12: ("meltwater", v12),
    13: ("barker", v13),
    14: ("elk_summer", v14),
    15: ("elk_winter", v15),
    16: ("elk_routes", v16),
    7: ("moose", lambda: keyed(7, [(31, 72, 193), (0, 174, 148), (70, 215, 90)],
        [(0.2, 1.6), (1.6, 2.8), (2.8, 4.0)],
        "Winter range, then best habitat, then where moose gather (the key's order).", on_top=(3,))),
    8: ("mule_deer", lambda: keyed(8, [(31, 72, 193), (70, 215, 255)], [(0.3, 1.8), (1.8, 3.2)],
        "Winter range, then where the herds gather.", on_top=(2,))),
    9: ("black_bear", lambda: keyed(9, [(49, 150, 63), (255, 195, 40), (255, 123, 0)],
        [(0.2, 1.4), (1.4, 2.6), (2.8, 4.0)],
        "Summer feeding, then fall feeding, then the conflict stripes, following the seasons.", on_top=(3,))),
    17: ("roads", v17),
    18: ("homes", v18),
    19: ("water_power", v19),
    20: ("railroad", v20),
}


# ---- render and check --------------------------------------------------------

def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def render(view, frames_only):
    name, make = ANIMS[view]
    p, why = make()
    d = os.path.join(OUT, f"{view}_{name}")
    fdir = os.path.join(d, "frames")
    os.makedirs(fdir, exist_ok=True)
    for f in glob.glob(os.path.join(fdir, "*.png")):
        os.remove(f)
    n = math.ceil(p.length() * FPS)
    for i in range(n):
        a = ease((i / FPS - p.t0) / p.dur)[:, :, None]
        frame = p.base_at(i / FPS) * (1 - a) + p.img * a
        Image.fromarray(np.rint(frame).astype(np.uint8)).save(os.path.join(fdir, f"{i:04d}.png"), compress_level=1)
    if not frames_only:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(fdir, "%04d.png"),
                        "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
                        os.path.join(d, "loop.mp4")], check=True)
    return d, p, why


def check(view, d, p, frames_only):
    files = sorted(glob.glob(os.path.join(d, "frames", "*.png")))
    allowed = lit(p.img) | lit(p.base)
    ceiling = np.maximum(p.img, p.base)
    for mask, color, _, _ in p.pre:            # the under-fills come from the still's own colours
        allowed |= mask
        ceiling[mask] = np.maximum(ceiling[mask], color)
    x, y = MARKER
    box = (slice(y - 12, y + 13), slice(x - 12, x + 13))
    size_ok, dark_ok, marker_ok = True, True, True
    for f in files:
        fr = np.asarray(Image.open(f))
        if fr.shape != (H, W, 3):
            size_ok = False
            continue
        dark_ok &= not (lit(fr.astype(np.float32)) & ~allowed).any()
        marker_ok &= bool((fr[box].astype(np.float32) <= ceiling[box] + 1).all())
    last = np.asarray(Image.open(files[-1])).astype(np.float32)
    diff = np.abs(last - p.img).mean(axis=(0, 1)) / 255
    lines = [
        ("size 1280x720 RGB", size_ok, f"{len(files)} frames"),
        ("no light outside still/base", dark_ok, ""),
        ("last frame = still", bool((diff <= 0.01).all()), "mean diff " + " ".join(f"{v:.4f}" for v in diff)),
        ("marker spot untouched", marker_ok, ""),
    ]
    if not frames_only:
        mp4 = os.path.join(d, "loop.mp4")
        try:
            dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                        "csv=p=0", mp4], capture_output=True, text=True, check=True).stdout)
        except (subprocess.CalledProcessError, ValueError):
            dur = 0.0
        lines.append(("loop.mp4 4 to 10 s", 4 <= dur <= 10, f"{dur:.2f} s"))
    ok = True
    for what, good, note in lines:
        print(f"{'PASS' if good else 'FAIL'}  view {view:2d}  {what}  {note}".rstrip())
        ok &= good
    return ok


PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Nederland Mapper: slide animations for review</title>
<style>
  /* Dark page: the videos are projector light on black, so they are judged against black. */
  :root {{ color-scheme: dark; --bg: #0d0f10; --fg: #ecefee; --muted: #b4bcbb; --rule: #2a2f31; }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; background: var(--bg); color: var(--fg);
         font: 17px/1.5 system-ui, -apple-system, "Segoe UI", sans-serif; }}
  header, main, footer {{ max-width: 1240px; margin: 0 auto; padding: 0 20px; }}
  header {{ padding-top: 32px; }}
  h1 {{ font-size: 1.7rem; margin: 0 0 6px; }}
  header p, footer p {{ color: var(--muted); margin: 0 0 8px; max-width: 70ch; }}
  h2 {{ font-size: 1.35rem; margin: 48px 0 0; padding-bottom: 8px; border-bottom: 3px solid var(--topic); }}
  article {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 16px 24px;
            padding: 24px 0; border-bottom: 1px solid var(--rule); }}
  h3 {{ font-size: 1.1rem; margin: 0 0 4px; }}
  .slide p {{ margin: 0 0 12px; }}
  .how {{ color: var(--muted); }}
  figure {{ margin: 0; }}
  figcaption {{ color: var(--muted); font-size: 0.9rem; margin-top: 4px; }}
  video, img {{ display: block; width: 100%; height: auto; background: #000; }}
  video:focus-visible {{ outline: 3px solid var(--fg); outline-offset: 2px; }}
  footer {{ padding: 32px 20px 48px; }}
</style>
</head>
<body>
<header>
  <h1>Slide animations</h1>
  <p>Each animation builds up the slide's projected picture and ends on it, then holds. Left: the animation as it
  would play on the model (it loops here). Right: the current still. The "You are here" marker is not in either;
  the projector draws it.</p>
</header>
<main>
{body}
</main>
<footer><p>Built by animations/make_slide_animations.py. Rerun it after a layer picture changes.</p></footer>
<script>
  // No autoplay for visitors who ask for less motion; the controls still play it.
  if (matchMedia("(prefers-reduced-motion: reduce)").matches)
    document.querySelectorAll("video").forEach(v => {{ v.removeAttribute("autoplay"); v.pause(); }});
</script>
</body>
</html>
"""


def write_preview():
    import html
    sys.path.insert(0, os.path.join(ROOT, "nederland-projection", "controller"))
    from exhibit_content import TOPICS
    out = []
    for topic in TOPICS:
        rows = []
        for view in dict.fromkeys(s["view"] for s in topic["slides"]):
            if view not in ANIMS:
                continue
            d = f"{view}_{ANIMS[view][0]}"
            if not os.path.exists(os.path.join(OUT, d, "loop.mp4")):
                continue
            slides = "".join(
                f"<h3>{html.escape(s['head']['en'])}</h3>"
                + (f"<p>{html.escape(s['text']['en'])}</p>" if s.get("text") else "<p>(map key only)</p>")
                for s in topic["slides"] if s["view"] == view)
            about = open(os.path.join(OUT, d, "about.txt")).read().strip()
            still_rel = os.path.relpath(glob.glob(os.path.join(ROOT, "layer-images", f"{view} *", "*.png"))[0], OUT)
            rows.append(
                f'<article><div class="slide">{slides}<p class="how"><strong>What moves:</strong> {html.escape(about)}</p>'
                f'<p class="how">View {view}</p></div>'
                f'<figure><video src="{d}/loop.mp4" width="1280" height="720" autoplay muted loop playsinline controls '
                f'aria-label="Animation for view {view}"></video><figcaption>Animation</figcaption></figure>'
                f'<figure><img src="{html.escape(still_rel)}" width="1280" height="720" loading="lazy" '
                f'alt="Current still for view {view}"><figcaption>Current still</figcaption></figure></article>')
        if rows:
            out.append(f'<section style="--topic: {topic["color"]}"><h2>{html.escape(topic["title"]["en"])}</h2>'
                       + "".join(rows) + "</section>")
    with open(os.path.join(OUT, "preview.html"), "w") as f:
        f.write(PAGE.format(body="\n".join(out)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", nargs="+", type=int, choices=sorted(ANIMS), help="views to build")
    ap.add_argument("--frames-only", action="store_true", help="skip ffmpeg (and the preview)")
    a = ap.parse_args()
    start, ok, n = time.time(), True, 0
    for view in a.only or sorted(ANIMS):
        d, p, why = render(view, a.frames_only)
        with open(os.path.join(d, "about.txt"), "w") as f:
            f.write(why + "\n")
        ok &= check(view, d, p, a.frames_only)
        n += 1
    if not a.frames_only:
        write_preview()
    print(f"{'PASS' if ok else 'FAIL'}  all  built {n} in {time.time() - start:.0f} s")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()

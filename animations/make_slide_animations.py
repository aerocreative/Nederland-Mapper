#!/usr/bin/env python3
"""Animations of the touchscreen slides' projected pictures (views 1, 2, 7-9, 11-23).

Each animation builds up the slide's existing still (layer-images/<view> .../*.png)
and ends on it exactly, then holds. Nothing new is drawn: every frame is a blend of
the still and a "base" picture (black, or a dimmed copy of a real picture), with a
start time per pixel. Motion only reveals parts in the order or direction the slide
text gives (uphill, downhill, summer to winter, out of town).

Version 2 adds, on the same lit pixels only: patchy "grow in" reveals (random order),
a white flash at the tip of running lines, pulses that keep travelling along finished
lines, and slow shimmers. Colours are back to the key's by the last frame.

    python3 animations/make_slide_animations.py               # all views
    python3 animations/make_slide_animations.py --only 15 16  # some views
    python3 animations/make_slide_animations.py --frames-only # skip ffmpeg

Writes animations/<view>_<name>/frames/0000.png ... and loop.mp4, plus anim0.png ... and
anim.txt: the same plan as data pictures, which the mapper turns into frames on the GPU (the
video is only its fallback). Then checks the output and prints PASS/FAIL lines (exit 1 on any FAIL).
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
HOLD = 1.2               # seconds on the finished still at the end (story time)
SPEED = 2.0              # playback runs this many times faster than the story times below (user, 2026-12-02:
                         # "make the animations go faster"); frames stay at FPS, so the Pi decodes no more per second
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


_noise = {}


def rank(a):
    """0..1 by rank, so a reveal ordered by it moves at a steady rate."""
    r = np.empty(a.size, np.float32)
    r[np.argsort(a, axis=None)] = np.linspace(0, 1, a.size, dtype=np.float32)
    return r.reshape(a.shape)


def noise(seed, scale=48, blocks=0):
    """Smooth random field 0..1 (same every run). blocks: mix in square cells of that size, so small
    dots such as buildings each get one value."""
    key = (seed, scale, blocks)
    if key not in _noise:
        rng = np.random.default_rng(seed)

        def layer(s, how):
            low = rng.random((H // s + 3, W // s + 3)).astype(np.float32)
            return np.asarray(Image.fromarray(low, "F").resize((W, H), how))
        a = layer(scale, Image.BICUBIC) + 0.35 * layer(max(scale // 4, 2), Image.BICUBIC)
        if blocks:
            a = 0.4 * a + layer(blocks, Image.NEAREST)
        _noise[key] = rank(a)
    return _noise[key]


def tmap(order, t0, t1, fade):
    return (t0 + order * max(t1 - t0 - fade, 0)).astype(np.float32)


# ---- timing: every pixel gets a start time and a fade length -----------------

FLASH_LEN = 0.28         # seconds to the peak of the white flash when a pixel arrives


class Plan:
    def __init__(self, img, base=None):
        self.img, self.base = img, np.zeros_like(img) if base is None else base
        self.t0 = np.zeros((H, W), np.float32)
        self.dur = np.full((H, W), 0.6, np.float32)
        self.todo = lit(img) | lit(self.base)   # pixels nobody has timed yet
        self.pre = []                            # (mask, colour, start, dur) laid on the base first
        self.flash = np.zeros((H, W), np.float32)
        self.waves = []                          # travelling light on finished parts
        x, y = MARKER
        self.safe = np.ones((H, W), bool)        # effects never brighten the "You are here" spot
        self.safe[y - 14:y + 15, x - 14:x + 15] = False

    def under(self, top, grounds, check=True):
        """A part drawn on top of an area (hatch, stripes) shows that area until its own turn, so it
        does not open dark holes. Only where the still shows mostly that area around the part.
        grounds: (mask, colour, start, dur) of the areas it can lie on; start may be a per-pixel map.
        check=False: the data says the part lies inside the area everywhere."""
        for mask, color, start, dur in grounds:
            m = top & (mostly(mask) if check else True)
            self.pre.append((m, np.array(color, np.float32), start, dur))
            top = top & ~m

    def _set(self, m, t0, dur, flash):
        self.t0[m] = t0[m] if isinstance(t0, np.ndarray) else t0
        self.dur[m] = dur
        if flash:
            self.flash[m & self.safe] = flash
        self.todo &= ~m

    def fade(self, mask, t0, t1, flash=0.0):
        self._set(mask & self.todo, t0, t1 - t0, flash)

    def grow(self, mask, t0, t1, order, fade=0.5, flash=0.0):
        """Organic reveal: pixels arrive in the order of a noise field instead of all together."""
        self._set(mask & self.todo, tmap(order, t0, t1, fade), fade, flash)

    def sweep(self, mask, seeds, t0, t1, bridge=2, reverse=False, tail=0.45, head=0.0):
        """Light runs along mask away from the seeds (towards them if reverse). head: strength of the
        white flash at the running tip. Returns (position 0..1 along the direction of travel, reached)."""
        m = mask & self.todo
        path = dilate(m, bridge)                 # bridges dashes and anti-aliased gaps
        dist = geodesic(path, dilate(seeds, 1) & path)
        reached = m & np.isfinite(dist)
        frac = np.zeros((H, W), np.float32)
        if reached.any():
            frac[reached] = dist[reached] / max(dist[reached].max(), 1)
        if reverse:
            frac = 1 - frac
        self._set(reached, t0 + frac * (t1 - t0 - tail), tail, head)
        self.fade(m & ~reached, t1 - 0.8, t1)    # pieces the light cannot reach
        return frac, reached

    def rest(self, t0, t1):
        self.fade(self.todo.copy(), t0, t1)

    def flow(self, mask, pos, travel, period, on, off, depth=0.5):
        """Between on and off, the part dims a little and bright crests travel towards higher pos
        (0..1, `travel` seconds end to end). Never brighter than the still."""
        idx = np.nonzero(mask)
        self.waves.append(("flow", idx, pos[idx] * travel, period, on, off, depth))

    def comet(self, mask, pos, on, off, width=0.05, strength=0.9):
        """One white crest runs from pos 0 to pos 1 between on and off."""
        idx = np.nonzero(mask & self.safe)
        self.waves.append(("comet", idx, pos[idx], width, on, off, strength))

    def run(self, mask, arrive, period, off, strength=0.85):
        """Bright crests run along an already lit line: each pixel lights when t reaches its
        `arrive` time (seconds), then again every `period`, until off."""
        idx = np.nonzero(mask & self.safe)
        self.waves.append(("run", idx, arrive[idx], period, float(arrive[idx].min()), off, strength))

    def length(self):
        end = float((self.t0 + self.dur).max())
        if self.flash.any():
            end = max(end, float(self.t0[self.flash > 0].max()) + 4 * FLASH_LEN)
        for w in self.waves:
            end = max(end, w[5])
        return end + HOLD

    def base_at(self, t):
        b = self.base.copy()
        for mask, color, start, dur in self.pre:
            ts = start[mask] if isinstance(start, np.ndarray) else start
            a = np.atleast_1d(ease((t - ts) / dur))[:, None]
            b[mask] = b[mask] * (1 - a) + color * a
        return b

    def maps(self):
        """The plan as data pictures for the mapper's shader (LayerSource::drawAnimShader), so the Pi
        draws each frame on the GPU instead of decoding a video. Returns (list of RGBA uint8 arrays,
        wave rows). anim0: base RGB, flash. anim1: start time (ms, 16 bit), wave position (16 bit).
        anim2: fade length (10 ms), wave number, under-fill start (ms, 16 bit). anim3 (only if the plan
        has under-fills): under-fill RGB, its fade length (10 ms). anim4 (only view 14): a second
        under-fill, same layout (fade length 0 = none here), start in anim.txt."""
        def u16(a):
            a = np.rint(a).astype(np.int64)
            assert a.min() >= 0 and a.max() <= 65535, (a.min(), a.max())
            return (a >> 8).astype(np.uint8), (a & 255).astype(np.uint8)

        def u8(a):
            a = np.rint(a).astype(np.int64)
            assert a.min() >= 0 and a.max() <= 255, (a.min(), a.max())
            return a.astype(np.uint8)

        base = u8(np.clip(self.base, 0, 255))
        wave = np.zeros((H, W), np.uint8)
        wpos = np.zeros((H, W), np.float32)
        rows = []
        for n, (kind, idx, pos, par, on, off, amt) in enumerate(self.waves, start=1):
            assert not wave[idx].any(), "two waves on one pixel"
            scale = max(float(pos.max()), 1e-3)
            wave[idx], wpos[idx] = n, pos / scale
            rows.append((n, kind, par, on, off, amt, scale))
        assert len(rows) <= 4, "the shader takes 4 waves"
        # Under-fills, in the order base_at() lays them: a pixel's first goes in anim3, a second
        # (only view 14: calving stripes over gathering areas) in anim4, whose start is one number.
        pre = [base.copy(), base.copy()]
        tpre = np.zeros((H, W), np.float32)
        dpre = [np.ones((H, W), np.float32), np.zeros((H, W), np.float32)]   # 0 = no second one here
        count = np.zeros((H, W), np.int8)
        start2 = []
        for mask, color, start, dur in self.pre:
            for k in (0, 1):
                m = mask & (count == k)
                if not m.any():
                    continue
                pre[k][m] = u8(color)
                dpre[k][m] = dur
                if k == 0:
                    tpre[m] = start[m] if isinstance(start, np.ndarray) else start
                else:
                    start2.append(float(np.unique(start[m])[0]) if isinstance(start, np.ndarray) else float(start))
                    assert not isinstance(start, np.ndarray) or len(np.unique(start[m])) == 1
            assert not (mask & (count >= 2)).any(), "three under-fills on one pixel"
            count[mask] += 1
        assert len(set(start2)) <= 1, "second under-fills must share one start"
        t0h, t0l = u16(self.t0 * 1000)
        ph, pl = u16(wpos * 65535)
        tph, tpl = u16(tpre * 1000)
        out = [np.dstack([base, u8(self.flash * 255)]),
               np.dstack([t0h, t0l, ph, pl]),
               np.dstack([u8(np.maximum(self.dur * 100, 1)), wave, tph, tpl])]
        if self.pre:
            out.append(np.dstack([pre[0], u8(np.maximum(dpre[0] * 100, 1))]))
        if start2:
            out.append(np.dstack([pre[1], u8(np.where(dpre[1] > 0, np.maximum(dpre[1] * 100, 1), 0))]))
        self.start2 = start2[0] if start2 else 0.0
        return out, rows

    def frame(self, t):
        a = ease((t - self.t0) / self.dur)[:, :, None]
        f = self.base_at(t) * (1 - a) + self.img * a
        if not hasattr(self, "_fi"):
            self._fi = np.nonzero(self.flash)
        fi = self._fi
        if len(fi[0]):
            x = np.maximum((t - self.t0[fi]) / FLASH_LEN, 0)
            k = self.flash[fi] * x * np.exp(1 - x) * (1 - ease((x - 2) / 2))     # up fast, gone by x = 4
            f[fi] += (255 - f[fi]) * k[:, None]
        for kind, idx, pos, par, on, off, amt in self.waves:
            env = float(ease((t - on) / 0.4) * (1 - ease((t - (off - 0.5)) / 0.5)))
            if env <= 0:
                continue
            if kind == "flow":
                crest = (0.5 + 0.5 * np.cos(2 * np.pi * (t - on - pos) / par)) ** 2
                f[idx] *= (1 - amt * env * (1 - crest))[:, None]
            elif kind == "run":
                dt = t - pos
                k = amt * env * np.clip(dt / 0.1, 0, 1) * (0.5 + 0.5 * np.cos(2 * np.pi * dt / par)) ** 3
                f[idx] += (255 - f[idx]) * k[:, None]
            else:
                s = (t - on) / (off - on) * 1.2 - 0.1
                f[idx] += (255 - f[idx]) * (amt * env * np.exp(-((pos - s) / par) ** 2))[:, None]
        return f


# ---- one plan per view -------------------------------------------------------

def foliage_classes():
    names = list(FOLIAGE)
    return names, nearest(still(1), [FOLIAGE[n] for n in names])


def climb(p, names, idx, groups, t, order, step=0.9, span=1.7):
    for g in groups:
        p.grow(np.isin(idx, [names.index(n) for n in g]), t, t + span, order)
        t += step
    return t + span - step


def v1():
    img = still(1)
    names, idx = foliage_classes()
    p = Plan(img)
    order = noise(1)
    t = climb(p, names, idx, [("ponderosa", "mixed_conifer"), ("lodgepole", "aspen"), ("spruce_fir",),
                              ("limber",), ("tundra",), ("rock", "snow")], 0.3, order)
    p.grow(p.todo.copy(), t - 0.6, t + 1.0, order)
    return p, ("Plant cover grows in patch by patch, band by band, in the order the slides climb: canyon "
               "and town trees, lodgepole and aspen, spruce-fir, limber pine, tundra, then rock and snow. "
               "Shrub, meadow, willow and water come in last. The patchy order inside a band is random, "
               "not data.")


def zone(view, groups, why):
    img = still(view)
    names, idx = foliage_classes()
    lit_zone = np.isin(idx, [names.index(n) for n in ZONES[view]])
    base = img.copy()
    base[lit_zone] *= 0.16                     # the same dimming the still uses for the other zones
    p = Plan(img, base)
    t = climb(p, names, idx, groups, 0.5, noise(view), step=1.0, span=1.9)
    p.rest(0, 0.01)                            # everything else is already at its final level
    p.flow(lit_zone, noise(view + 50, 30), 1.6, 1.6, t, t + 3.0, depth=0.22)
    return p, why + " The zone grows in patch by patch (random order), then shimmers gently."


def water_classes(img):
    #  0 black, 1 drainage fill, 2 streams to Barker, 3 lakes, 4 other creeks, 5 pale (outline, ice, meltwater)
    return nearest(img, [(0, 0, 0), (0, 38, 58), (0, 215, 255), (0, 150, 255), (40, 95, 170), (170, 245, 250)])


def barker(view, why):
    img = still(view)
    idx = water_classes(img)
    p = Plan(img)
    pale = idx == 5
    p.sweep(pale, pale & disc(BARKER, 110), 0.2, 2.4, bridge=3, tail=0.4)   # outline, both ways from the outlet
    p.grow(idx == 1, 0.6, 2.6, noise(view), fade=0.6)
    lakes = (idx == 3) & disc(BARKER, 70)
    pos, reached = p.sweep(idx == 2, lakes, 2.2, 5.0, reverse=True, head=0.8)
    if view == 2:
        p.grow(idx == 4, 3.0, 5.0, noise(view + 7))
    p.fade(p.todo.copy(), 4.6, 5.6, flash=0.5)                              # lakes and the reservoir
    p.flow(reached, pos, 4.0, 1.3, 5.4, 8.4, depth=0.5)
    return p, why


def glacier_points():
    pts = [to_px(lat, lon) for lat, lon in GLACIERS.values()]
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.array([np.hypot(xx - x, (yy - y) * 1.78) for x, y in pts], np.float32)
    return pts, r.argmin(axis=0), r.min(axis=0)


def v11():
    img = still(11)
    p = Plan(img, still(2) * 0.3)              # opens on all the water, dim, for context
    pts, owner, r = glacier_points()
    ice = lit(img)
    for i in range(len(pts)):
        p.fade(ice & (owner == i), 1.0 + 0.6 * i, 1.5 + 0.6 * i, flash=0.9)
    p.grow(p.todo.copy(), 1.4, 4.2, noise(11), fade=0.8)
    p.flow(ice, r / 20, 1.0, 1.2, 4.4, 7.2, depth=0.5)
    return p, ("Opens on the whole water picture, dim. The five glaciers flash on one at a time while "
               "everything else fades away, then each one ripples from its centre outward. The order "
               "(as listed in make_story_pictures.py) carries no meaning.")


def downstream(net, starts, start_time, speed):
    """Follow the drawn creeks from the start pixels to where they leave the picture, by the shortest
    way along the lines. Returns (mask, arrival time per pixel). This is read off the picture, not
    flow data: a glacier sits at the head of its creek, so the way out of the frame is downstream."""
    edge = np.zeros((H, W), bool)
    edge[:3] = edge[-3:] = True
    edge[:, :3] = edge[:, -3:] = True
    d = geodesic(net, net & edge)
    arrive = np.full((H, W), np.inf, np.float32)
    ys, xs = np.nonzero(starts & np.isfinite(d))
    for i in np.argsort(start_time[ys, xs]):
        y, x = int(ys[i]), int(xs[i])
        t = float(start_time[y, x])
        while d[y, x] > 0 and not np.isfinite(arrive[y, x]):
            arrive[y, x] = t
            win = d[max(y - 1, 0):y + 2, max(x - 1, 0):x + 2]
            dy, dx = np.unravel_index(win.argmin(), win.shape)
            ny, nx = max(y - 1, 0) + int(dy), max(x - 1, 0) + int(dx)
            if d[ny, nx] >= d[y, x]:
                break
            y, x, t = ny, nx, t + 1 / speed
    for _ in range(3):                                   # widen from the centre line to the drawn line
        for sy, sx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            arrive = np.minimum(arrive, np.roll(arrive, (sy, sx), (0, 1)))
    mask = net & np.isfinite(arrive)
    return mask, np.where(mask, arrive, 0).astype(np.float32)


def v12():
    img = still(12)
    pts, owner, r = glacier_points()
    ice = r <= 20
    pale = img.min(axis=2) > 110
    p = Plan(img)
    for i in range(len(pts)):
        p.fade(ice & (owner == i), 1.2 + 0.3 * i, 1.8 + 0.3 * i, flash=0.9)
    pos, reached = p.sweep(pale, ice, 2.4, 4.6, bridge=6, tail=0.3)
    creeks = p.todo.copy()
    p.grow(creeks, 0.2, 1.8, noise(12), fade=0.6)
    p.flow(reached, pos, 2.2, 1.1, 4.6, 8.7, depth=0.75)
    # The water carries on down the creek each path joins.
    joined = np.where(reached, p.t0 + 0.3, 0).astype(np.float32)
    for _ in range(6):
        for sy, sx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            joined = np.maximum(joined, np.roll(joined, (sy, sx), (0, 1)))
    stem, arrive = downstream(creeks, creeks & (joined > 0), joined, speed=330)
    p.run(stem, arrive, 1.1, 8.7)
    return p, ("The creeks grow in first, dim. The glaciers flash on one by one. Meltwater runs dot by "
               "dot along the dotted paths away from the ice, then bright pulses carry on down the creek "
               "each path joins, to the edge of the model. Which way is downstream is read off the "
               "picture (the shortest way along the creek out of the frame), not taken from flow data.")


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
    order, fade = noise(14), 0.5
    summer_t = tmap(order, 0.2, 2.4, fade)
    p.under(e["conc"], [(e["summer"], (30, 105, 45), summer_t, fade)], check=False)
    p.under(e["calving"], [(e["summer"] | e["conc"], (30, 105, 45), summer_t, fade)])   # stripes over the range
    p.under(e["calving"], [(e["conc"], (60, 190, 80), 2.4, 1.0)])                       # then over gathering areas
    p.grow(e["summer"], 0.2, 2.4, order, fade)
    p.fade(e["conc"], 2.4, 3.4, flash=0.4)
    p.grow(e["calving"], 3.6, 5.0, noise(15), fade, flash=0.4)
    p.rest(3.6, 5.0)
    p.flow(e["conc"], noise(114, 60), 1.8, 1.8, 5.2, 7.8, depth=0.22)
    return p, ("The summer range grows in patch by patch (random order). The places herds gather flash "
               "on, the calving stripes follow, and the gathering places keep a slow shimmer.")


def v15():
    img, summer = still(15), still(14)
    e = elk_parts(img)
    p = Plan(img, summer)                      # starts on the summer picture of slide 3.1
    p.grow(e["winter"], 1.0, 4.0, noise(15), fade=0.6)
    p.fade(e["wconc"], 3.8, 4.8, flash=0.45)
    p.grow(p.todo.copy(), 1.4, 4.0, noise(16), fade=0.6)      # summer-only ground dissolves to black
    p.flow(e["wconc"], noise(115, 60), 1.8, 1.8, 5.0, 7.6, depth=0.22)
    return p, ("Starts on the summer picture (view 14). The summer ranges dissolve away in patches "
               "while the winter ranges grow in, so the move down to the blue areas is visible. The "
               "winter gathering places flash on last and shimmer.")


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
    pos, reached = p.sweep(routes, seeds, 0.6, 4.6, bridge=3, head=0.9)
    p.rest(0, 0.01)
    p.flow(reached & ~e["cross"], pos, 4.0, 1.3, 4.8, 8.0, depth=0.55)
    return p, ("Opens on both ranges, dim. A bright tip runs along each yellow route from its summer end "
               "towards the winter range, and the red crossings flash as it reaches them. Pulses then "
               "keep travelling the routes the same way while the crossings stay lit.")


def keyed(view, palette, steps, why, on_top=()):
    """Grow the key's colours in, in key order. on_top: key numbers drawn over the earlier areas
    (hatches); until they come in they show the area under them instead of black."""
    img = still(view)
    idx = nearest(img, [(0, 0, 0)] + palette)
    p = Plan(img)
    order, fade = noise(view), 0.5
    for k in on_top:
        p.under(idx == k, [(idx == g, palette[g - 1], tmap(order, *steps[g - 1], fade), fade) for g in range(1, k)])
    for k, (t0, t1) in enumerate(steps, start=1):
        p.grow(idx == k, t0, t1, order, fade, flash=0.45 if k in on_top else 0)
    end = steps[-1][1]
    p.rest(end - 1.0, end)
    p.flow(idx == len(palette), noise(view + 100, 60), 1.8, 1.8, end + 0.2, end + 3.0, depth=0.22)
    return p, why + " Each area grows in patch by patch (random order); the last one flashes on and shimmers."


def context(img):
    """The dim brown roads under views 18-20."""
    r, g, b = img[:, :, 0], img[:, :, 1], img[:, :, 2]
    return lit(img) & (img.max(axis=2) <= 115) & (r >= b) & (g >= b)


def v17():
    img = still(17)
    p = Plan(img)
    roads = lit(img)
    pos, reached = p.sweep(roads, roads & disc(TOWN, 40), 0.3, 5.0, bridge=2, tail=0.5, head=0.7)
    p.flow(reached, pos, 5.0, 1.4, 5.2, 8.0, depth=0.35)
    return p, ("Roads draw outward from town along their own lines with a bright tip, then soft pulses "
               "keep heading out of Nederland along them.")


def v18():
    img = still(18)
    idx = nearest(img, [(0, 0, 0), (255, 170, 90), (255, 45, 45)])
    p = Plan(img)
    p.fade(context(img), 0.2, 1.0)
    p.grow(idx == 1, 1.0, 4.8, noise(18, 60, blocks=6), fade=0.25, flash=0.8)
    stations = p.todo.copy()
    p.fade(stations, 5.0, 5.6, flash=1.0)
    p.flow(stations, np.zeros((H, W), np.float32), 1.0, 1.0, 5.8, 8.0, depth=0.6)
    return p, ("The roads come up dim. Buildings twinkle on in clusters, in random order (the picture "
               "has no build dates). The fire stations flash on last and beat slowly.")


def v19():
    img = still(19)
    idx = nearest(img, [(0, 0, 0), (45, 110, 255), (60, 205, 255), (120, 255, 80)])
    p = Plan(img)
    p.fade(context(img), 0.2, 1.0)
    p.grow(idx == 1, 1.0, 2.4, noise(19), fade=0.5)
    wpos, wreached = p.sweep(idx == 2, dilate(idx == 1, 5), 2.2, 4.0, bridge=3, head=0.8)
    ppos, preached = p.sweep(idx == 3, dilate((idx == 2) | (idx == 1), 14), 3.8, 6.2, bridge=4, head=0.9)
    p.rest(5.4, 6.2)
    p.flow(wreached, wpos, 2.0, 1.2, 6.2, 8.6, depth=0.45)
    p.flow(preached, ppos, 3.0, 0.9, 6.2, 8.6, depth=0.55)
    return p, ("Roads dim, then the reservoir fills, then light runs out along the dam and water pipes, "
               "then along the power lines from the dam end: the slide's order (a dam built to make "
               "electricity). Pulses keep running along pipes and power lines. Lines that do not touch "
               "the dam or pipes just fade in.")


def v20():
    img = still(20)
    p = Plan(img)
    p.fade(context(img), 0.2, 1.0)
    rail = lit(img) & ~context(img)
    xs = np.where(rail.any(axis=0))[0]
    east_end = rail & (np.arange(W)[None, :] >= xs.max() - 6)
    pos, reached = p.sweep(rail, east_end, 1.0, 4.4, bridge=6, tail=0.5, head=1.0)
    p.comet(reached, 1 - pos, 4.6, 7.2)
    return p, ("Roads dim, then a bright tip runs along the railroad from the east edge into the Moffat "
               "Tunnel dashes in the west, and a second light runs back east: trains run both ways.")


ANIMS = {
    1: ("forest_climb", v1),
    21: ("foliage_town", lambda: zone(21, [("ponderosa",), ("mixed_conifer",), ("lodgepole", "aspen")],
         "Town-level forest brightens: ponderosa (sunny slopes), Douglas-fir (shady), then lodgepole and aspen.")),
    22: ("foliage_high", lambda: zone(22, [("spruce_fir",), ("limber",)],
         "High forest brightens: spruce and fir, then limber pine on the ridges.")),
    23: ("foliage_above", lambda: zone(23, [("tundra",), ("rock",), ("snow",)],
         "Above the trees: tundra, then bare rock, then snow and ice.")),
    2: ("creeks_all", lambda: barker(2,
        "The Barker outline draws itself from the outlet while the drainage fills in. A bright tip runs "
        "down every stream that feeds Barker, from its far ends to the reservoir. The other creeks grow in "
        "without a direction (the picture does not say which way they flow), the lakes flash on, and "
        "pulses keep flowing down the Barker streams.")),
    11: ("glaciers", v11),
    12: ("meltwater", v12),
    13: ("barker", lambda: barker(13,
        "The outline of the land that drains to Barker draws itself from the outlet while the area fills "
        "in. A bright tip runs down the streams from their far ends to the reservoir, the reservoir "
        "flashes on, and pulses keep flowing downstream.")),
    14: ("elk_summer", v14),
    15: ("elk_winter", v15),
    16: ("elk_routes", v16),
    7: ("moose", lambda: keyed(7, [(31, 72, 193), (0, 174, 148), (70, 215, 90)],
        [(0.2, 2.0), (1.8, 3.4), (3.4, 4.8)],
        "Winter range, then best habitat, then where moose gather (the key's order).", on_top=(3,))),
    8: ("mule_deer", lambda: keyed(8, [(31, 72, 193), (70, 215, 255)], [(0.3, 2.4), (2.4, 4.0)],
        "Winter range, then where the herds gather.", on_top=(2,))),
    9: ("black_bear", lambda: keyed(9, [(49, 150, 63), (255, 195, 40), (255, 123, 0)],
        [(0.2, 2.0), (1.8, 3.4), (3.4, 4.8)],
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


KINDS = {"flow": 1, "run": 2, "comet": 3}


def write_maps(d, p):
    """anim0..3.png and anim.txt for the mapper. Returns the maps and wave rows."""
    maps, rows = p.maps()
    for i in range(5):
        f = os.path.join(d, f"anim{i}.png")
        if i < len(maps):
            Image.fromarray(maps[i], "RGBA").save(f, optimize=True)
        elif os.path.exists(f):
            os.remove(f)
    with open(os.path.join(d, "anim.txt"), "w") as f:
        f.write("# Read by the mapper (LayerSource::loadAnimMaps). Made by animations/make_slide_animations.py.\n")
        f.write(f"speed {SPEED}\nend {p.length() - HOLD:.3f}\nmaps {len(maps)}\nunder2 {p.start2:.4f}\n")
        for n, kind, par, on, off, amt, scale in rows:
            f.write(f"wave {n} {KINDS[kind]} {par:.4f} {on:.4f} {off:.4f} {amt:.4f} {scale:.6f}\n")
    return maps, rows


def replay(maps, rows, img, t, start2=0.0):
    """One frame from the data pictures, the same sums as the mapper's shader (0..255 out). Used to
    check that the pictures carry the plan without visible loss."""
    m = [a.astype(np.float32) / 255 for a in maps]
    if len(m) == 3:
        m.append(m[0])                       # the shader binds anim0 there too: under-fill = base
    a0, a1, a2, a3 = m[:4]
    t0 = (a1[..., 0] * 65280 + a1[..., 1] * 255) / 1000
    pos = (a1[..., 2] * 65280 + a1[..., 3] * 255) / 65535
    dur = a2[..., 0] * 2.55
    wid = np.rint(a2[..., 1] * 255)
    tpre = (a2[..., 2] * 65280 + a2[..., 3] * 255) / 1000
    dpre = np.maximum(a3[..., 3] * 2.55, 0.01)
    b = a0[..., :3] + (a3[..., :3] - a0[..., :3]) * ease((t - tpre) / dpre)[..., None]
    if len(m) == 5:
        a4 = m[4]
        on = a4[..., 3] > 0                  # alpha 0: this pixel has no second under-fill
        b += (a4[..., :3] - b) * (on * ease((t - start2) / np.maximum(a4[..., 3] * 2.55, 0.01)))[..., None]
    f = b + (img / 255 - b) * ease((t - t0) / dur)[..., None]
    x = np.maximum((t - t0) / FLASH_LEN, 0)
    k = a0[..., 3] * x * np.exp(1 - x) * (1 - ease((x - 2) / 2))
    f += (1 - f) * k[..., None]
    for n, kind, par, on, off, amt, scale in rows:
        sel = wid == n
        p = pos[sel] * scale
        env = float(ease((t - on) / 0.4) * (1 - ease((t - (off - 0.5)) / 0.5)))
        if env <= 0:
            continue
        g = f[sel]
        if kind == "flow":
            c = 0.5 + 0.5 * np.cos(2 * np.pi * (t - on - p) / par)
            g *= (1 - amt * env * (1 - c * c))[:, None]
        elif kind == "run":
            dt = t - p
            c = 0.5 + 0.5 * np.cos(2 * np.pi * dt / par)
            g += (1 - g) * (amt * env * np.clip(dt / 0.1, 0, 1) * c * c * c)[:, None]
        else:
            s = (t - on) / (off - on) * 1.2 - 0.1
            g += (1 - g) * (amt * env * np.exp(-((p - s) / par) ** 2))[:, None]
        f[sel] = g
    return np.clip(f, 0, 1) * 255


def render(view, frames_only):
    name, make = ANIMS[view]
    p, why = make()
    d = os.path.join(OUT, f"{view}_{name}")
    fdir = os.path.join(d, "frames")
    os.makedirs(fdir, exist_ok=True)
    for f in glob.glob(os.path.join(fdir, "*.png")):
        os.remove(f)
    p.maps_out = write_maps(d, p)
    n = math.ceil(p.length() / SPEED * FPS)
    for i in range(n):
        frame = np.clip(p.frame(i * SPEED / FPS), 0, 255)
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
    maps, rows = p.maps_out
    err = max(float(np.abs(np.clip(p.frame(t), 0, 255) - replay(maps, rows, p.img, t, p.start2)).max())
              for t in np.linspace(0, p.length() - HOLD, 7))
    lines.append(("data pictures = frames", err <= 2, f"{len(maps)} maps, worst {err:.2f} of 255"))
    if not frames_only:
        mp4 = os.path.join(d, "loop.mp4")
        try:
            dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                        "csv=p=0", mp4], capture_output=True, text=True, check=True).stdout)
        except (subprocess.CalledProcessError, ValueError):
            dur = 0.0
        lines.append(("loop.mp4 2 to 10 s", 2 <= dur <= 10, f"{dur:.2f} s"))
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
<title>Nederland Mapper: slide animations v2</title>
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
  <h1>Slide animations, version 2</h1>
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

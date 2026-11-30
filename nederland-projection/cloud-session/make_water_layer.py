#!/usr/bin/env python3
"""Water & Glaciers layer for the Nederland model, drawn from the LANDFIRE LF2020_Elev 30 m DEM (EPSG:3857).

Output: a 1280x720 PNG covering exactly the model footprint, black background, no text.
"""
import heapq, json, math, sys
import numpy as np
import rasterio
from rasterio.windows import from_bounds
from PIL import Image, ImageDraw, ImageFilter

DEM = sys.argv[1]
OUT_DIR = sys.argv[2]

# Footprint (nederland-map-spec)
W, E, S, N = -11768878.90, -11737352.26, 4848668.45, 4880289.21
CW, CH = 2680, 2688            # working canvas
OW, OH = 1280, 720             # delivered size

# Colours
C_BARKER_STREAM = (0, 215, 255)
C_WSHED_FILL = (0, 38, 58)
C_WSHED_EDGE = (162, 232, 254)
C_STREAM = (40, 95, 170)
C_LAKE = (0, 150, 255)
C_GLACIER = (235, 250, 255)
C_MELT = (200, 216, 224)

GLACIERS = {  # USGS GNIS points
    "Arapaho": (40.02328, -105.64780), "Isabelle": (40.06328, -105.64498), "Navajo": (40.05583, -105.64639),
    "Arikaree": (40.05000, -105.64167), "Fair": (40.06008, -105.65716)}
BARKER_DAM = (39.9660, -105.4925)   # near the dam; the outflow cell is the biggest-accumulation cell close to this
GAGE = (39.9617, -105.5042)        # USGS 06725500 Middle Boulder Creek at Nederland, published 93.8 km2

def merc(lat, lon):
    return 6378137 * math.radians(lon), 6378137 * math.log(math.tan(math.radians(45 + lat / 2)))

# ---- read DEM with a margin around the footprint (flow can enter from outside the box)
with rasterio.open(DEM) as r:
    a = r.read(1).astype(np.float64)
    tr = r.transform
    nd = r.nodata
res = tr.a
x0, y0 = tr.c, tr.f            # top-left corner of the raster
H, Wd = a.shape
nodata_mask = (a == nd)
a[nodata_mask] = -1000.0          # edge slivers: act as outlets, never drawn
print("dem", a.shape, "res", res, "range", np.nanmin(a), np.nanmax(a))

def cell(lat, lon):
    X, Y = merc(lat, lon)
    return int((y0 - Y) / res), int((X - x0) / res)

# ---- lakes: flat connected areas (hydro-flattened water surfaces) before filling
from scipy import ndimage
flat = np.zeros_like(a, bool)
same_r = np.zeros_like(a, bool); same_r[:, 1:] = a[:, 1:] == a[:, :-1]
same_d = np.zeros_like(a, bool); same_d[1:, :] = a[1:, :] == a[:-1, :]
flat = same_r | same_d
flat[:, :-1] |= same_r[:, 1:]
flat[:-1, :] |= same_d[1:, :]
lab, n = ndimage.label(flat)
sizes = ndimage.sum(flat, lab, range(1, n + 1))
MIN_LAKE_CELLS = 4             # at 94 m cells: 3.5 ha
lake = np.isin(lab, [i + 1 for i, s in enumerate(sizes) if s >= MIN_LAKE_CELLS]) & ~nodata_mask
print("lakes:", int(lake.sum()), "cells")
for lid in [i + 1 for i, sz in enumerate(sizes) if sz >= MIN_LAKE_CELLS]:
    ii, jj = np.nonzero(lab == lid)
    if nodata_mask[ii[0], jj[0]]: continue
    print("  lake", lid, "cells", len(ii), "ground km2 %.2f" % (len(ii) * res * res * math.cos(math.radians(39.99))**2 / 1e6), "elev", a[ii[0], jj[0]], "centre px(1280)", int((jj.mean()+0.5)*1280/335), int((ii.mean()+0.5)*720/336))

# ---- priority-flood fill with epsilon so every cell drains
filled = a.copy()
EPS = 1e-3
done = np.zeros_like(a, bool)
heap = []
for i in range(H):
    for j in (0, Wd - 1):
        heapq.heappush(heap, (a[i, j], i, j)); done[i, j] = True
for j in range(Wd):
    for i in (0, H - 1):
        if not done[i, j]: heapq.heappush(heap, (a[i, j], i, j)); done[i, j] = True
nbrs = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
while heap:
    z, i, j = heapq.heappop(heap)
    for di, dj in nbrs:
        ni, nj = i + di, j + dj
        if 0 <= ni < H and 0 <= nj < Wd and not done[ni, nj]:
            done[ni, nj] = True
            if filled[ni, nj] <= z: filled[ni, nj] = z + EPS
            heapq.heappush(heap, (filled[ni, nj], ni, nj))
print("filled; raised cells:", int((filled > a + 1e-9).sum()))

# ---- D8 directions (steepest descent) and accumulation
dist = np.array([math.sqrt(2) if di and dj else 1 for di, dj in nbrs])
best = np.full(a.shape, -1, int)
bestdrop = np.zeros(a.shape)
for k, (di, dj) in enumerate(nbrs):
    sh = np.full(a.shape, np.nan)
    src = filled[max(0, di):H + min(0, di), max(0, dj):Wd + min(0, dj)]
    sh[max(0, -di):H + min(0, -di), max(0, -dj):Wd + min(0, -dj)] = src
    drop = (filled - sh) / dist[k]
    better = np.nan_to_num(drop, nan=-1) > bestdrop
    best[better] = k; bestdrop[better] = drop[better]
order = np.argsort(filled, axis=None)[::-1]      # highest first
acc = np.ones(a.shape)
flat_idx_i, flat_idx_j = np.unravel_index(order, a.shape)
down = np.full(a.shape, -1, np.int64)
for i, j in zip(flat_idx_i, flat_idx_j):
    k = best[i, j]
    if k < 0: continue
    ni, nj = i + nbrs[k][0], j + nbrs[k][1]
    down[i, j] = ni * Wd + nj
    acc[ni, nj] += acc[i, j]
LAT_MID = 39.99
GROUND = math.cos(math.radians(LAT_MID)) ** 2   # Mercator cell area -> ground area
acc_km2 = acc * (res * res) * GROUND / 1e6

# ---- Barker outflow cell and watershed
bi, bj = cell(*BARKER_DAM)
win = acc_km2[bi - 3:bi + 4, bj - 3:bj + 4]
oi, oj = np.unravel_index(win.argmax(), win.shape); oi += bi - 3; oj += bj - 3
print("Barker outflow cell", oi, oj, "accum", acc_km2[oi, oj], "km2")
gi, gj = cell(*GAGE)
win = acc_km2[gi - 2:gi + 3, gj - 2:gj + 3]
print("gage check: max accumulation within 2 cells of USGS 06725500 =", win.max(), "km2 (USGS 93.8)")
# upstream set: iterate cells from low to high; a cell is in the watershed if its downstream cell is
inws = np.zeros(a.shape, bool); inws[oi, oj] = True
for i, j in zip(flat_idx_i[::-1], flat_idx_j[::-1]):
    d = down[i, j]
    if d >= 0 and inws.flat[d]: inws[i, j] = True
inws[oi, oj] = True
print("Barker watershed", inws.sum() * res * res * GROUND / 1e6, "km2")

# ---- glacier meltwater paths
paths = {}
for name, ll in GLACIERS.items():
    i, j = cell(*ll)
    p = [(i, j)]
    seen = {(i, j)}
    while True:
        d = down[i, j]
        if d < 0: break
        i, j = divmod(int(d), Wd)
        if (i, j) in seen or acc_km2[i, j] > 25 or nodata_mask[i, j]: break   # stop when it joins a big creek
        seen.add((i, j)); p.append((i, j))
    paths[name] = p
    print(name, "path cells", len(p), "ends in Barker watershed:", bool(inws[p[-1]]))

# ---- render on the working canvas
sx = CW / (E - W); sy = CH / (N - S)
def px(i, j):
    X = x0 + (j + 0.5) * res; Y = y0 - (i + 0.5) * res
    return ((X - W) * sx, (N - Y) * sy)

img = Image.new("RGB", (CW, CH), (0, 0, 0))
d = ImageDraw.Draw(img)

# watershed fill + edge (from a mask image, smoothed)
m = Image.fromarray((inws * 255).astype(np.uint8))
# resample the mask to canvas space
mi = m.transform((CW, CH), Image.AFFINE,
                 ((E - W) / CW / res, 0, (W - x0) / res, 0, (N - S) / CH / res, (y0 - N) / res),
                 resample=Image.BILINEAR).filter(ImageFilter.GaussianBlur(6))
mask = mi.point(lambda v: 255 if v > 127 else 0)
img.paste(Image.new("RGB", (CW, CH), C_WSHED_FILL), mask=mask)
edge = mask.filter(ImageFilter.MaxFilter(13))
edge = Image.fromarray(np.array(edge) - np.array(mask.filter(ImageFilter.MinFilter(3))))
img.paste(Image.new("RGB", (CW, CH), C_WSHED_EDGE), mask=edge)

# streams: trace from heads downstream, smooth, draw (widest last so junctions look right)
def width(km2, inside):
    base = 7 if inside else 5
    return base + 3.0 * math.log1p(km2)
def chaikin(pts, n=2):
    for _ in range(n):
        out = [pts[0]]
        for p, q in zip(pts[:-1], pts[1:]):
            out.append((0.75 * p[0] + 0.25 * q[0], 0.75 * p[1] + 0.25 * q[1]))
            out.append((0.25 * p[0] + 0.75 * q[0], 0.25 * p[1] + 0.75 * q[1]))
        out.append(pts[-1]); pts = out
    return pts
def draw_network(arr, col, inside):
    has_up = np.zeros(a.shape, bool)
    ii, jj = np.nonzero(arr)
    for i, j in zip(ii, jj):
        dd = down[i, j]
        if dd >= 0 and arr.flat[dd]: has_up.flat[dd] = True
    heads = [(i, j) for i, j in zip(ii, jj) if not has_up[i, j]]
    drawn = np.zeros(a.shape, bool)
    segs = []
    for h in heads:
        i, j = h; path = [(i, j)]
        while True:
            dd = down[i, j]
            if dd < 0: break
            ni, nj = divmod(int(dd), Wd)
            path.append((ni, nj))
            if not arr[ni, nj] or drawn[ni, nj]: break
            drawn[ni, nj] = True; i, j = ni, nj
        if len(path) < 2: continue
        pts = chaikin([px(*c) for c in path])
        # width grows along the path: split into chunks by accumulation
        k = len(pts) // max(1, len(path) - 1)
        for n in range(len(path) - 1):
            seg = pts[n * k:(n + 1) * k + 1]
            if len(seg) < 2: continue
            segs.append((acc_km2[path[n]], seg))
    for w_km2, seg in sorted(segs, key=lambda t: t[0]):
        w = width(w_km2, inside)
        d.line(seg, fill=col, width=int(round(w)), joint="curve")
        for p in (seg[0], seg[-1]):
            d.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=col)
stream_in = inws & (acc_km2 >= 0.6) & ~nodata_mask
stream_out = ~inws & (acc_km2 >= 2.5) & ~nodata_mask
draw_network(stream_out, C_STREAM, False)
draw_network(stream_in, C_BARKER_STREAM, True)

# lakes
lm = Image.fromarray((lake * 255).astype(np.uint8)).transform((CW, CH), Image.AFFINE,
    ((E - W) / CW / res, 0, (W - x0) / res, 0, (N - S) / CH / res, (y0 - N) / res), resample=Image.BILINEAR)
lm = lm.filter(ImageFilter.GaussianBlur(5)).point(lambda v: 255 if v > 120 else 0)
img.paste(Image.new("RGB", (CW, CH), C_LAKE), mask=lm)

# glacier meltwater: dotted path
for name, p in paths.items():
    pts = [px(i, j) for i, j in p]
    # resample along the path every 14 px, dots of 5 px
    acc_len = 0; last = pts[0]; nxt = 0
    for q in pts[1:]:
        seg = math.hypot(q[0] - last[0], q[1] - last[1])
        while nxt <= acc_len + seg:
            t = (nxt - acc_len) / seg if seg else 0
            x, y = last[0] + (q[0] - last[0]) * t, last[1] + (q[1] - last[1]) * t
            d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=C_MELT)
            nxt += 14
        acc_len += seg; last = q
# glacier dots
for name, ll in GLACIERS.items():
    x, y = px(*cell(*ll))
    d.ellipse([x - 26, y - 26, x + 26, y + 26], fill=(0, 0, 0))
    d.ellipse([x - 22, y - 22, x + 22, y + 22], fill=C_GLACIER)
    d.ellipse([x - 12, y - 12, x + 12, y + 12], fill=(0, 0, 0))
    d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=C_GLACIER)

img.save(f"{OUT_DIR}/2_water_preview.png")
img.resize((OW, OH), Image.LANCZOS).save(f"{OUT_DIR}/2_water.png")
json.dump({"barker_watershed_km2": float(inws.sum() * res * res * GROUND / 1e6),
           "gage_km2": float(acc_km2[gi - 2:gi + 3, gj - 2:gj + 3].max()),
           "outflow_cell": [int(oi), int(oj)],
           "lake_cells": int(lake.sum()),
           "glacier_paths_end_in_barker": {k: bool(inws[v[-1]]) for k, v in paths.items()}},
          open(f"{OUT_DIR}/water_stats.json", "w"), indent=1)
print("done")

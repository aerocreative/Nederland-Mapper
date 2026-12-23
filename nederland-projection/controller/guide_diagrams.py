"""
Drawings for the staff guide (staff_guide.py names them per page).

Each function draws on a Tk canvas of size w x h. `c` holds the colours and the
font family, set by nederland_control.py:
    c["fg"], c["muted"]   lines and labels
    c["go"]               what staff move or press (the picture, its handles, green keys)
    c["stop"]             keys never to press
    c["look"]             things to check
    c["dark"]             text on a green or red key
    c["panel"]            background
    c["font"]             font family; c["px"] label size in px
Everything is drawn in proportion to w and h so it fits any panel size.
"""


def _font(c, scale=1.0, bold=False):
    return (c["font"], -max(11, int(c["px"] * scale)), "bold" if bold else "normal")


def _label(cv, x, y, text, c, color=None, anchor="center", scale=1.0, bold=False, width=0):
    cv.create_text(x, y, text=text, fill=color or c["muted"], font=_font(c, scale, bold), anchor=anchor,
                   width=width or None, justify="center" if anchor == "center" else "left")


def _quad(cv, pts, color, width=3, dash=None):
    flat = [v for p in pts for v in p]
    cv.create_polygon(*flat, outline=color, fill="", width=width, dash=dash)


def _dots(cv, pts, color, r):
    for x, y in pts:
        cv.create_oval(x - r, y - r, x + r, y + r, fill=color, outline="")


def _arrow(cv, x0, y0, x1, y1, color, width=3):
    cv.create_line(x0, y0, x1, y1, fill=color, width=width, arrow="last",
                   arrowshape=(4 * width, 5 * width, 2 * width))


def _model_base(cv, w, h, c, box=None, label_y=None):
    """The model's base as a dashed outline, labelled. Returns its corners."""
    x0, y0, x1, y1 = box or (w * 0.16, h * 0.16, w * 0.84, h * 0.78)
    cv.create_rectangle(x0, y0, x1, y1, outline=c["muted"], width=2, dash=(6, 4))
    _label(cv, (x0 + x1) / 2, label_y or y1 + h * 0.08, "Corners of the model's base", c)
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def misaligned(cv, w, h, c):
    base = _model_base(cv, w, h, c)
    (x0, y0), (x1, _), (_, y1), _ = base
    # A valley on the model and the projected stream that should sit in it.
    valley = [(x0 + (x1 - x0) * t, y0 + (y1 - y0) * (0.35 + 0.25 * t * t)) for t in (0.05, 0.3, 0.55, 0.8, 0.95)]
    cv.create_line(*[v for p in valley for v in p], fill=c["muted"], width=6, smooth=True, capstyle="round")
    dx, dy = w * 0.07, -h * 0.07
    cv.create_line(*[v for p in valley for v in (p[0] + dx, p[1] + dy)], fill=c["go"], width=3, smooth=True)
    _quad(cv, [(x + dx, y + dy) for x, y in base], c["go"])
    _label(cv, x1 + dx, y0 + dy - h * 0.06, "Picture", c, c["go"], anchor="e", bold=True)
    _label(cv, (x0 + x1) / 2 + dx, y0 + (y1 - y0) * 0.16 + dy, "Stream beside its valley", c, c["look"], bold=True)


def screens(cv, w, h, c):
    # Touchscreen on the left, the projected picture on the model on the right.
    tx0, ty0, tx1, ty1 = w * 0.04, h * 0.30, w * 0.36, h * 0.60
    px0, py0, px1, py1 = w * 0.46, h * 0.12, w * 0.96, h * 0.74
    cv.create_rectangle(tx0, ty0, tx1, ty1, outline=c["fg"], width=3)
    _label(cv, (tx0 + tx1) / 2, ty1 + h * 0.08, "Touchscreen", c)
    cv.create_rectangle(px0, py0, px1, py1, outline=c["fg"], width=3)
    _label(cv, (px0 + px1) / 2, py1 + h * 0.08, "Picture on the model", c)
    # The pointer's path: out of the right edge of the touchscreen, onto the model.
    sx, sy = (tx0 + tx1) / 2, (ty0 + ty1) / 2
    ex, ey = (px0 + px1) / 2, (py0 + py1) / 2
    cv.create_line(sx, sy, (tx1 + px0) / 2, sy - h * 0.12, ex, ey, fill=c["go"], width=3, smooth=True,
                   arrow="last", arrowshape=(12, 15, 6))
    s = h * 0.07                                   # the mouse pointer at the end
    cv.create_polygon(ex, ey, ex, ey + s, ex + s * 0.3, ey + s * 0.75, ex + s * 0.7, ey + s * 0.7,
                      fill=c["fg"], outline=c["panel"], width=1)
    _label(cv, w / 2, h * 0.92, "Off the right edge, then click once", c, c["go"], bold=True)


def move(cv, w, h, c):
    base = _model_base(cv, w, h, c)
    dx, dy = -w * 0.08, -h * 0.08
    pic = [(x + dx, y + dy) for x, y in base]
    _quad(cv, pic, c["go"])
    _dots(cv, pic, c["go"], max(4, w * 0.015))
    mx, my = sum(p[0] for p in pic) / 4, sum(p[1] for p in pic) / 4
    r = min(w, h) * 0.14
    for ex, ey in ((mx + r, my), (mx - r, my), (mx, my + r), (mx, my - r)):
        _arrow(cv, mx, my, ex, ey, c["go"])
    _label(cv, mx, my + r + h * 0.07, "Drag from inside", c, c["go"], bold=True)


def resize(cv, w, h, c):
    cx, cy = w * 0.46, h * 0.50
    hw, hh = w * 0.24, h * 0.24

    def box(k):
        return [(cx - hw * k, cy - hh * k), (cx + hw * k, cy - hh * k), (cx + hw * k, cy + hh * k), (cx - hw * k, cy + hh * k)]
    big = 1.42
    _quad(cv, box(big), c["go"], width=2, dash=(6, 4))
    pic = box(1.0)
    _quad(cv, pic, c["go"])
    _dots(cv, pic, c["go"], max(4, w * 0.015))
    # The scale handle: a line from the middle to the top-right corner, ending in a square.
    qx, qy = pic[1]
    cv.create_line(cx, cy, qx, qy, fill=c["fg"], width=2)
    s = max(7, w * 0.025)
    cv.create_rectangle(qx - s, qy - s, qx + s, qy + s, fill=c["fg"], outline="")
    _arrow(cv, qx + s, qy - s, cx + hw * big - 2, cy - hh * big + 2, c["go"])
    _label(cv, w * 0.97, cy - hh * big - h * 0.07, "Drag out: bigger", c, c["go"], anchor="e", bold=True)
    _label(cv, cx, cy + hh * big + h * 0.07, "Drag in: smaller", c, c["go"], bold=True)


def corners(cv, w, h, c):
    base = _model_base(cv, w, h, c, box=(w * 0.16, h * 0.14, w * 0.84, h * 0.72), label_y=h * 0.95)
    k = (w * 0.10, h * 0.08)
    off = [(-k[0], -k[1] * 1.5), (k[0] * 0.8, k[1]), (k[0] * 1.2, -k[1]), (-k[0] * 0.6, k[1] * 1.4)]
    pic = [(x + ox, y + oy) for (x, y), (ox, oy) in zip(base, off)]
    _quad(cv, pic, c["go"])
    r = max(5, w * 0.018)
    _dots(cv, pic, c["go"], r)
    for (x, y), (bx, by) in zip(pic, base):
        cv.create_line(x, y, bx, by, fill=c["fg"], width=2, arrow="last", arrowshape=(8, 10, 4))
    x, y = base[0]                       # inside the base: the dot itself is at the drawing's top edge
    _label(cv, x + r, y + h * 0.08, "Corner dot", c, c["go"], anchor="w", bold=True)


def keys(cv, w, h, c):
    def cap(x, y, text, color, kw):
        kh = h * 0.13
        cv.create_rectangle(x, y, x + kw, y + kh, fill=color, outline="")
        _label(cv, x + kw / 2, y + kh / 2, text, c, c["dark"], bold=True)
        return x + kw + w * 0.025

    unit = w * 0.115
    _label(cv, 0, h * 0.05, "Use", c, c["go"], anchor="w", bold=True)
    x = 0
    for t in ("3", "1", "z", "+", "−"):
        x = cap(x, h * 0.12, t, c["go"], unit)
    x = 0
    for t in ("←", "→", "↑", "↓"):
        x = cap(x, h * 0.29, t, c["go"], unit)
    cap(x, h * 0.29, "Shift", c["go"], unit * 2)
    _label(cv, 0, h * 0.53, "Never", c, c["stop"], anchor="w", bold=True)
    x = 0
    for t, n in (("Backspace", 3), ("Delete", 2), ("Tab", 1.4)):
        x = cap(x, h * 0.60, t, c["stop"], unit * n)
    x = 0
    for t in ("q", "t", "g", "h", "c"):
        x = cap(x, h * 0.77, t, c["stop"], unit)


def shutdown(cv, w, h, c):
    # The touchscreen menu with the staff strip, and the mouse and keyboard that open it.
    sx0, sy0, sx1, sy1 = w * 0.02, h * 0.06, w * 0.98, h * 0.62
    cv.create_rectangle(sx0, sy0, sx1, sy1, outline=c["fg"], width=3)
    n = 6
    gap = (sx1 - sx0) * 0.02
    bw = ((sx1 - sx0) - gap * (n + 1)) / n
    for i in range(n):
        x = sx0 + gap + i * (bw + gap)
        cv.create_rectangle(x, sy0 + h * 0.06, x + bw, sy1 - h * 0.15, outline=c["muted"], width=2)
    strip_y = sy1 - h * 0.12
    cv.create_rectangle(sx0 + 3, strip_y, sx1 - 3, sy1 - 3, fill=c["panel"], outline="")
    for x, text in ((sx0 + w * 0.05, "✕ Exit"), (sx0 + w * 0.36, "? Staff guide")):
        _label(cv, x, (strip_y + sy1) / 2, text, c, c["go"], anchor="w", bold=True, scale=0.95)
    _label(cv, w / 2, sy1 + h * 0.07, "Bottom of the menu", c)
    # Keyboard and mouse.
    ky = h * 0.80
    cv.create_rectangle(w * 0.18, ky, w * 0.62, ky + h * 0.14, outline=c["fg"], width=2)
    for row in range(2):
        for col in range(8):
            x = w * 0.21 + col * w * 0.048
            y = ky + h * 0.025 + row * h * 0.05
            cv.create_rectangle(x, y, x + w * 0.035, y + h * 0.035, outline=c["muted"])
    mx = w * 0.72
    cv.create_oval(mx, ky - h * 0.01, mx + w * 0.08, ky + h * 0.16, outline=c["fg"], width=2)
    cv.create_line(mx + w * 0.04, ky - h * 0.01, mx + w * 0.04, ky + h * 0.06, fill=c["fg"], width=2)
    _label(cv, w * 0.86, ky + h * 0.07, "USB", c, anchor="w")


def projector(cv, w, h, c):
    # Side view: ceiling, projector pointing down, light falling on the model.
    cv.create_line(w * 0.05, h * 0.06, w * 0.95, h * 0.06, fill=c["muted"], width=3)
    _label(cv, w * 0.06, h * 0.12, "Ceiling", c, anchor="w")
    px, py = w * 0.50, h * 0.22
    cv.create_line(px, h * 0.06, px, py - h * 0.05, fill=c["fg"], width=3)
    cv.create_rectangle(px - w * 0.12, py - h * 0.05, px + w * 0.12, py + h * 0.05, fill=c["fg"], outline="")
    cv.create_rectangle(px - w * 0.03, py + h * 0.05, px + w * 0.03, py + h * 0.08, fill=c["muted"], outline="")
    _label(cv, px + w * 0.15, py, "Lens down", c, c["fg"], anchor="w", bold=True)
    # The model: a terrain line on a base.
    bx0, bx1, by = w * 0.24, w * 0.76, h * 0.80
    terrain = [(bx0, by - h * 0.04), (w * 0.33, by - h * 0.10), (w * 0.42, by - h * 0.06), (w * 0.52, by - h * 0.16),
               (w * 0.62, by - h * 0.07), (w * 0.70, by - h * 0.11), (bx1, by - h * 0.05)]
    cv.create_polygon(bx0, by, *[v for p in terrain for v in p], bx1, by, fill=c["muted"], outline="")
    cv.create_rectangle(bx0 - w * 0.02, by, bx1 + w * 0.02, by + h * 0.05, fill=c["fg"], outline="")
    _label(cv, (bx0 + bx1) / 2, by + h * 0.12, "Model", c)
    # Light cone, a little wider than the model on both sides.
    lx0, lx1 = bx0 - w * 0.10, bx1 + w * 0.10
    cv.create_line(px - w * 0.03, py + h * 0.08, lx0, by, fill=c["go"], width=2, dash=(6, 4))
    cv.create_line(px + w * 0.03, py + h * 0.08, lx1, by, fill=c["go"], width=2, dash=(6, 4))
    _label(cv, lx0 - w * 0.01, by - h * 0.18, "Spare\nspace", c, c["go"], anchor="e", scale=0.9)


def cables(cv, w, h, c):
    # Raspberry Pi 4 from above: GPIO pins along the top, USB and network on the right,
    # power and the two micro-HDMI ports along the bottom, display connector on the left.
    x0, y0, x1, y1 = w * 0.08, h * 0.14, w * 0.86, h * 0.66
    cv.create_rectangle(x0, y0, x1, y1, outline=c["fg"], width=3)
    _label(cv, (x0 + x1) / 2, y0 - h * 0.07, "Raspberry Pi 4, seen from above", c)
    for i in range(20):                                                     # GPIO header
        x = x0 + (x1 - x0) * 0.08 + i * (x1 - x0) * 0.032
        cv.create_rectangle(x, y0 + h * 0.03, x + (x1 - x0) * 0.018, y0 + h * 0.07, fill=c["muted"], outline="")
    for k in range(3):                                                      # USB and network
        yy = y0 + h * 0.04 + k * (y1 - y0) * 0.31
        cv.create_rectangle(x1 - w * 0.02, yy, x1 + w * 0.08, yy + (y1 - y0) * 0.24, outline=c["muted"], width=2)
    dx = x0 + (x1 - x0) * 0.04                                              # display (DSI)
    cv.create_rectangle(dx, y0 + (y1 - y0) * 0.30, dx + w * 0.025, y0 + (y1 - y0) * 0.75, fill=c["go"], outline="")
    _label(cv, dx + w * 0.045, y0 + (y1 - y0) * 0.52, "Touchscreen\nribbon (DSI)", c, c["go"], anchor="w",
           scale=0.9, bold=True)
    ports = (("Power\nUSB-C", 0.06, c["fg"]), ("Projector\nHDMI 0", 0.36, c["go"]), ("Unused\nHDMI 1", 0.66, c["muted"]))
    for text, at, color in ports:
        px = x0 + (x1 - x0) * at
        cv.create_rectangle(px, y1 - h * 0.05, px + w * 0.07, y1 + h * 0.03, fill=color, outline="")
        _label(cv, px + w * 0.035, y1 + h * 0.15, text, c, color, scale=0.9, bold=color == c["go"])


DRAW = {
    "misaligned": misaligned,
    "screens": screens,
    "move": move,
    "resize": resize,
    "corners": corners,
    "keys": keys,
    "shutdown": shutdown,
    "projector": projector,
    "cables": cables,
}

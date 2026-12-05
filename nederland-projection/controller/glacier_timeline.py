"""Glacier timeline: the animated part of the Water & Glaciers story.

A Tkinter widget for the touchscreen. It plays Arapaho Glacier's measured
sizes (glacier_record.py) along a time line and, each time the play head
reaches a measured year, asks the projector for that year's picture (views 24
to 27). The mapper's cross-dissolve turns those steps into the animation on
the model.

What the visitor sees:
  * on the left, the glacier's size that year as an ice-white disc inside a
    pale ring at its 1900 size, both to scale with each other (the same two
    shapes the projector draws on the model);
  * the year, large, and the area in acres;
  * a time line from 1900 to 1999 with a stop at each measured year. The
    play head moves at a steady speed, so the long gap from 1900 to 1960 takes
    longer than the short one from 1960 to 1973. Between stops the picture
    keeps the last measurement: nothing is invented in between;
  * Play / Pause, and every year stop can be tapped to jump there (that pauses).

It plays by itself when the slide opens and loops (hold on 1999, back to 1900).

Use in the controller (see FOR_PI_SESSION.md for the exact steps):

    from glacier_timeline import GlacierTimeline
    w = GlacierTimeline(panel, lang=self.lang, on_view=self.send_layer_if_changed,
                        start_year=saved_year, theme={...})
    w.pack(fill="both", expand=True)
    ...
    saved_year = w.year()     # before a language rebuild, to keep the place
    w.destroy()               # leaving the slide stops the timer by itself

Run this file on its own to try it in a window:
    python3 controller/glacier_timeline.py [--lang es] [--port 9000]
(--port sends the real /layer messages to a running mapper.)
"""
import tkinter as tk
import tkinter.font as tkfont

from glacier_record import ARAPAHO_RECORD, acres

TEXT = {
    "en": {"play": "Play", "pause": "Pause", "area": "about {n} acres"},
    "es": {"play": "Reproducir", "pause": "Pausa", "area": "unos {n} acres"},
}

# Defaults; the controller should pass its own colours in `theme`.
THEME = {
    "bg": "#0e1418",        # panel background
    "fg": "#f2f6f8",        # main text  (17.0:1 on bg)
    "muted": "#a9b8c1",     # secondary text (9.3:1 on bg)
    "accent": "#3b8ec2",    # Water & Glaciers topic colour: progress line and play head
    "track": "#33424c",     # unplayed part of the time line
    "ice": "#ebfaff",       # glacier, same as the projector and the slide key
    "ring": "#78b4d2",      # 1900 size, same as the projector's ring
    "button": "#1f2b33",    # Play/Pause face
    "button_down": "#2c3c47",
    "font": "DejaVu Sans",
}

YEARS_PER_SECOND = 15.0     # 1900 -> 1999 in about 6.6 s
TICK_MS = 40                # 25 updates a second while playing; nothing runs while paused
HOLD_FIRST_S = 1.5          # rest on 1900 before moving
HOLD_LAST_S = 3.5           # rest on 1999 before starting again
MIN_TAP = 56                # tap area of each year stop, px (above the 44 px minimum)


class GlacierTimeline(tk.Frame):
    def __init__(self, master, lang="en", on_view=None, start_year=None, autoplay=True,
                 theme=None, **kw):
        self.t = dict(THEME, **(theme or {}))
        super().__init__(master, bg=self.t["bg"], **kw)
        self.lang = lang if lang in TEXT else "en"
        self.on_view = on_view
        self.rec = ARAPAHO_RECORD
        self.y0, self.y1 = self.rec[0]["year"], self.rec[-1]["year"]
        self.pos = float(start_year if start_year is not None else self.y0)
        self.pos = min(max(self.pos, self.y0), self.y1)
        self.playing = autoplay
        self.hold = HOLD_FIRST_S if self.pos == self.y0 else 0.0
        self.step = None                 # index into rec currently shown
        self.job = None
        self.geo = None

        self.cv = tk.Canvas(self, bg=self.t["bg"], highlightthickness=0, bd=0)
        self.cv.pack(fill="both", expand=True)
        self.cv.bind("<Configure>", lambda e: self._layout())
        self.cv.bind("<ButtonPress-1>", self._press)
        self.cv.bind("<ButtonRelease-1>", self._release)
        self.bind("<Destroy>", self._on_destroy, add="+")
        self._fonts()
        self._set_step(self._index_at(self.pos), force=True)
        if self.playing:
            self._schedule()

    # ---- public ---------------------------------------------------------------
    def year(self):
        """Current position (to restore after a language rebuild)."""
        return self.pos

    def play(self):
        if self.pos >= self.y1:
            self.pos, self.hold = float(self.y0), HOLD_FIRST_S
            self._set_step(0)
        self.playing = True
        self._draw()
        self._schedule()

    def pause(self):
        self.playing = False
        self._cancel()
        self._draw()

    # ---- timing ---------------------------------------------------------------
    def _schedule(self):
        self._cancel()
        if self.playing:
            self.job = self.after(TICK_MS, self._tick)

    def _cancel(self):
        if self.job is not None:
            try:
                self.after_cancel(self.job)
            except tk.TclError:
                pass
            self.job = None

    def _on_destroy(self, event):
        if event.widget is self:
            self.playing = False
            self._cancel()

    def _tick(self):
        self.job = None
        dt = TICK_MS / 1000.0
        if self.hold > 0:                            # holding on a year: nothing moves, so no redraw
            self.hold -= dt
            self._schedule()
            return
        if self.pos >= self.y1:                      # end of the hold on the last year: loop
            self.pos, self.hold = float(self.y0), HOLD_FIRST_S
        else:
            self.pos = min(self.y1, self.pos + YEARS_PER_SECOND * dt)
            if self.pos >= self.y1:
                self.hold = HOLD_LAST_S
        self._set_step(self._index_at(self.pos))
        self._draw()
        self._schedule()

    def _index_at(self, year):
        i = 0
        for k, e in enumerate(self.rec):
            if e["year"] <= year + 1e-6:
                i = k
        return i

    def _set_step(self, i, force=False):
        if i == self.step and not force:
            return
        self.step = i
        if self.on_view:
            try:
                self.on_view(self.rec[i]["view"])
            except Exception as exc:                 # a projector hiccup must not stop the screen
                print(f"glacier_timeline: on_view failed: {exc}")

    # ---- input ----------------------------------------------------------------
    def _press(self, ev):
        g = self.geo
        if not g:
            return
        if self._in(ev, g["btn"]):
            self.cv.itemconfigure("btnface", fill=self.t["button_down"])
            self._pressed = "btn"
            return
        for i, box in enumerate(g["stops"]):
            if self._in(ev, box):
                self._pressed = i
                return
        self._pressed = None

    def _release(self, ev):
        p, self._pressed = getattr(self, "_pressed", None), None
        if not self.geo or p is None:
            return
        if p == "btn":
            self.cv.itemconfigure("btnface", fill=self.t["button"])
            if self._in(ev, self.geo["btn"]):
                self.pause() if self.playing else self.play()
        elif self._in(ev, self.geo["stops"][p]):
            self.playing = False
            self._cancel()
            self.pos, self.hold = float(self.rec[p]["year"]), 0.0
            self._set_step(p)
            self._draw()

    @staticmethod
    def _in(ev, box):
        x0, y0, x1, y1 = box
        return x0 <= ev.x <= x1 and y0 <= ev.y <= y1

    # ---- drawing --------------------------------------------------------------
    def _fonts(self):
        f = self.t["font"]
        self.f_year = tkfont.Font(family=f, size=-46, weight="bold")
        self.f_area = tkfont.Font(family=f, size=-26)
        self.f_small = tkfont.Font(family=f, size=-19)
        self.f_btn = tkfont.Font(family=f, size=-22, weight="bold")

    def _layout(self):
        w, h = self.cv.winfo_width(), self.cv.winfo_height()
        if w < 50 or h < 50:
            return
        pad = 10
        side = min(h - 2 * pad, int(w * 0.30))       # square for the size comparison
        cmp_box = (pad, (h - side) // 2, pad + side, (h - side) // 2 + side)
        left = cmp_box[2] + 28
        right = w - pad
        # Play/Pause: wide enough for the longer of its two words in this language.
        words = (TEXT[self.lang]["play"], TEXT[self.lang]["pause"])
        bw = max(self.f_btn.measure(s) for s in words) + 64
        bh = 52
        top = pad + 4
        btn = (right - bw, top, right, top + bh)
        # Time line in the lower part, stops spaced by year.
        ty = h - pad - self.f_small.metrics("linespace") - 26
        tx0 = left + 14
        tx1 = right - 24
        stops = []
        for e in self.rec:
            x = self._x(e["year"], tx0, tx1)
            stops.append((x - MIN_TAP / 2, ty - MIN_TAP / 2, x + MIN_TAP / 2, ty + MIN_TAP / 2))
        self.geo = {"w": w, "h": h, "cmp": cmp_box, "left": left, "top": top, "btn": btn,
                    "ty": ty, "tx0": tx0, "tx1": tx1, "stops": stops}
        self._draw()

    def _x(self, year, x0, x1):
        return x0 + (year - self.y0) / (self.y1 - self.y0) * (x1 - x0)

    def _draw(self):
        g = self.geo
        if not g or not self.winfo_exists():
            return
        t, cv, e = self.t, self.cv, self.rec[self.step]
        cv.delete("all")

        # Size comparison: areas to scale, the 1900 ring is the largest shape.
        x0, y0, x1, y1 = g["cmp"]
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        r_max = (x1 - x0) / 2 - 3
        r_now = r_max * (e["km2"] / self.rec[0]["km2"]) ** 0.5
        cv.create_oval(cx - r_max, cy - r_max, cx + r_max, cy + r_max, outline=t["ring"], width=2)
        cv.create_oval(cx - r_now, cy - r_now, cx + r_now, cy + r_now, fill=t["ice"], outline="")

        # Year and area.
        cv.create_text(g["left"], g["top"] - 6, anchor="nw", text=str(e["year"]),
                       font=self.f_year, fill=t["fg"])
        yw = self.f_year.measure(str(e["year"]))
        area = TEXT[self.lang]["area"].format(n=acres(e["km2"]))
        ax = g["left"] + yw + 18
        # On a narrow panel use the smaller size rather than run into the button.
        f = self.f_area if ax + self.f_area.measure(area) < g["btn"][0] - 12 else self.f_small
        cv.create_text(ax, g["top"] + 30, anchor="w", text=area, font=f, fill=t["muted"])

        # Play / Pause, with a drawn symbol (no font glyph needed).
        bx0, by0, bx1, by1 = g["btn"]
        cv.create_rectangle(bx0, by0, bx1, by1, fill=t["button"], outline=t["accent"], width=2,
                            tags="btnface")
        sx, sy = bx0 + 26, (by0 + by1) / 2
        if self.playing:
            for dx in (-6, 4):
                cv.create_rectangle(sx + dx - 3, sy - 10, sx + dx + 3, sy + 10, fill=t["fg"], outline="")
        else:
            cv.create_polygon(sx - 8, sy - 11, sx - 8, sy + 11, sx + 11, sy, fill=t["fg"], outline="")
        cv.create_text(sx + 22, sy, anchor="w", font=self.f_btn, fill=t["fg"],
                       text=TEXT[self.lang]["pause" if self.playing else "play"])

        # Time line: played part in the topic colour, stops at the measured years.
        ty, tx0, tx1 = g["ty"], g["tx0"], g["tx1"]
        xp = self._x(self.pos, tx0, tx1)
        cv.create_line(tx0, ty, tx1, ty, fill=t["track"], width=6, capstyle="round")
        cv.create_line(tx0, ty, xp, ty, fill=t["accent"], width=6, capstyle="round")
        for i, r in enumerate(self.rec):
            x = self._x(r["year"], tx0, tx1)
            here = i == self.step
            passed = r["year"] <= self.pos + 1e-6
            rad = 11 if here else 8
            cv.create_oval(x - rad, ty - rad, x + rad, ty + rad,
                           fill=t["ice"] if passed else t["bg"],
                           outline=t["ice"] if passed else t["muted"], width=2)
            cv.create_text(x, ty + 20, anchor="n", text=str(r["year"]), font=self.f_small,
                           fill=t["fg"] if here else t["muted"])
        # Play head (only while it sits between stops, so it never hides a stop).
        if all(abs(xp - self._x(r["year"], tx0, tx1)) > 10 for r in self.rec):
            cv.create_oval(xp - 6, ty - 6, xp + 6, ty + 6, fill=t["accent"], outline=t["fg"], width=2)


def _demo():
    import argparse
    import socket
    import struct

    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", default="en", choices=sorted(TEXT))
    ap.add_argument("--port", type=int, help="send /layer to a mapper on 127.0.0.1:PORT")
    ap.add_argument("--size", default="760x190")
    a = ap.parse_args()
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    def on_view(view):
        print("view", view, flush=True)
        if a.port:
            sock.sendto(b"/layer\0\0,i\0\0" + struct.pack(">i", view), ("127.0.0.1", a.port))

    root = tk.Tk()
    root.title("Glacier timeline")
    root.geometry(a.size)
    GlacierTimeline(root, lang=a.lang, on_view=on_view).pack(fill="both", expand=True)
    root.mainloop()


if __name__ == "__main__":
    _demo()

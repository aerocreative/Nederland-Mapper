#!/usr/bin/env python3
"""
Nederland Topographic Projection: touchscreen controller.

Runs full-screen on the Raspberry Pi's DSI touchscreen. Each button tells the
ofxPiMapper app (NederlandMapper) which layer to project onto the topographic
model by sending a tiny OSC message over UDP:

    /layer <int>     0 = idle; any other number = the picture ("view") of the
                     slide on screen (see exhibit_content.py)
    /play <int>      sent just before /layer when a visitor taps Next (or opens a
                     topic): the view's animation plays once, then its picture stays.
                     Back, a language switch or a mapper restart send /layer only.

V2: each topic is a short story of slides with large text. Every slide
projects its own picture and shows only the colours that matter on it; a
"Sources" slide ends each topic. The text lives in exhibit_content.py.

No third-party packages are needed: OSC is encoded by hand below, and the UI
uses Tkinter, which ships with Raspberry Pi OS (Desktop).

Usage:
    python3 nederland_control.py                 # auto-find DSI screen, full-screen
    python3 nederland_control.py --windowed      # 800x480 window for testing
    python3 nederland_control.py --host 127.0.0.1 --port 9000
    python3 nederland_control.py --geometry 720x1280+0+0
    python3 nederland_control.py --selftest      # draw every screen where nobody sees it
"""

import argparse
import base64
import io
import json
import os
import re
import socket
import struct
import subprocess
import sys
import time
import tkinter as tk
import tkinter.font as tkfont
import traceback

try:                      # optional: only used for the picture bars
    from PIL import Image, ImageOps
except ImportError:       # without it the bars show a drawn placeholder scene
    Image = None

# --------------------------------------------------------------------------
# Content: all visitor text, the picture of each slide and its map key are in
# exhibit_content.py (next to this file). Edit the words there.
# --------------------------------------------------------------------------

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from exhibit_content import TOPICS as LAYERS, TEMP_STOPS    # noqa: E402
from staff_guide import GUIDE                   # noqa: E402
from guide_diagrams import DRAW as GUIDE_DIAGRAMS   # noqa: E402
from glacier_timeline import GlacierTimeline

# Staff guide (staff_guide.py): shown after every start, before the visitor menu.
# Not after an automatic restart (crash or update): a visitor may be the next person to look.
GUIDE_AT_LAUNCH = not os.environ.get("NEDERLAND_NO_GUIDE")
GUIDE_TIMEOUT_S = 120       # untouched this long -> the exhibit starts by itself (0 = never)
GUIDE_PX = 19               # guide text size (px); one size, so the text never resizes on screen
GUIDE_HOLD_MS = 3000        # hold a finger on the home title this long to open the guide
GUIDE_ACCENT = "#c9d6cf"
# Colour code of the staff guide (staff_guide.py marks): green = press or tap, red = never
# press, amber = check or wait. Dark text on green and red keys; amber is used as text colour.
GUIDE_GO = "#7cc68a"
GUIDE_STOP = "#f07a6e"
GUIDE_LOOK = "#e8b84a"
GUIDE_DARK = "#0b100e"
GUIDE_MARK = re.compile(r"\[(!?)(.+?)\]|\{(.+?)\}")

IDLE_LAYER = 0

# Written by scripts/live_temperature.py after each update (RAM, not the SD card).
LIVE_SUMMARY_FILE = os.path.join(os.environ.get("XDG_RUNTIME_DIR") or "/tmp",
                                 "nederland", "live_temperature.json")
LIVE_STALE_S = 30 * 60      # older readings are shown as "no new readings since ..."

# Screen language. Starts in DEFAULT_LANG every time the controller starts.
LANGS = ("en", "es")
DEFAULT_LANG = "en"

# Words on buttons and screens, per language.
UI = {
    "en": {
        "subtitle": "Tap a topic to light up the model",
        "loading": "Starting the projector",
        "loading_sub": "The menu will appear when it's ready",
        "reconnect": "Projector restarting",
        "home": "⌂  Home",
        "prev": "‹  Back",
        "next": "Next  ›",
        "to_sources": "Sources  ›",
        "done": "Done  ✓",
        "sources": "Sources",
        "sources_more": "Official websites",
        "switch_lang": "Español",          # the button shows the OTHER language
        "sound_on": "Sound on", "sound_off": "Sound off",   # shows the current state
        "live_now": "Latest readings ({time}): {lo}°F to {hi}°F.",
        "live_stale": "No new readings since {time}, so the map shows the last ones received.",
        "live_none": "Live readings are not available yet.",
        "wind_now": "The wind is blowing {lo} to {hi} mph across the map, mostly from the {frm}.",
        "wind_mixed": "The wind is blowing {lo} to {hi} mph across the map, from different directions.",
        "wind_calm": "The air is calm across the map.",
        "compass": ["north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest"],
        "precip_none": "The forecast for this hour has no snow or rain over the map.",
        "precip_snow": "The forecast for this hour has snow over about {snow}% of the map.",
        "precip_rain": "The forecast for this hour has rain over about {rain}% of the map.",
        "precip_both": "The forecast for this hour has snow over about {snow}% of the map and rain over about {rain}%.",
        "today": "Today",
        "days": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
        "cal_snow": "Snow\n{snow} in",
        "cal_rain": "Rain",
        "fc_none": "The forecast is not available yet.",
    },
    "es": {
        "subtitle": "Toque un tema para iluminar el modelo",
        "loading": "Iniciando el proyector",
        "loading_sub": "El menú aparecerá cuando esté listo",
        "reconnect": "Reiniciando el proyector",
        "home": "⌂  Inicio",
        "prev": "‹  Atrás",
        "next": "Siguiente  ›",
        "to_sources": "Fuentes  ›",
        "done": "Listo  ✓",
        "sources": "Fuentes",
        "sources_more": "Sitios oficiales",
        "switch_lang": "English",
        "sound_on": "Sonido sí", "sound_off": "Sonido no",
        "live_now": "Últimas lecturas ({time}): de {lo}°F a {hi}°F.",
        "live_stale": "No hay lecturas nuevas desde {time}, así que el mapa muestra las últimas recibidas.",
        "live_none": "Las lecturas en vivo aún no están disponibles.",
        "wind_now": "El viento sopla de {lo} a {hi} mph en el mapa, sobre todo del {frm}.",
        "wind_mixed": "El viento sopla de {lo} a {hi} mph en el mapa, desde distintas direcciones.",
        "wind_calm": "El aire está en calma en todo el mapa.",
        "compass": ["norte", "noreste", "este", "sureste", "sur", "suroeste", "oeste", "noroeste"],
        "precip_none": "Para esta hora no se prevé nieve ni lluvia en el mapa.",
        "precip_snow": "Para esta hora se prevé nieve en cerca del {snow}% del mapa.",
        "precip_rain": "Para esta hora se prevé lluvia en cerca del {rain}% del mapa.",
        "precip_both": "Para esta hora se prevé nieve en cerca del {snow}% del mapa y lluvia en cerca del {rain}%.",
        "today": "Hoy",
        "days": ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"],
        "cal_snow": "Nieve\n{snow} pulg.",
        "cal_rain": "Lluvia",
        "fc_none": "El pronóstico aún no está disponible.",
    },
}

def tr(layer, key, lang):
    """A topic's "title" / "short" in `lang` (English if there is no translation)."""
    value = layer[key]
    return value.get(lang) or value["en"]

def live_summary(lang):
    """One line about the latest live-temperature readings, in `lang`."""
    words = UI[lang]
    try:
        with open(LIVE_SUMMARY_FILE) as f:
            s = json.load(f)
        t = float(s["time"])
        lo, hi = round(s["min"]), round(s["max"])
    except (OSError, ValueError, KeyError, TypeError):
        return words["live_none"]
    lt = time.localtime(t)
    clock = time.strftime("%I:%M", lt).lstrip("0") + (
        (" AM" if lt.tm_hour < 12 else " PM") if lang == "en"
        else (" a. m." if lt.tm_hour < 12 else " p. m."))
    if time.localtime().tm_yday != lt.tm_yday:     # Spanish writes the day first
        clock = (f"{lt.tm_mday}/{lt.tm_mon}" if lang == "es" else f"{lt.tm_mon}/{lt.tm_mday}") + f" {clock}"
    if time.time() - t > LIVE_STALE_S:
        return words["live_stale"].format(time=clock)
    return words["live_now"].format(time=clock, lo=lo, hi=hi)

def weather_text(tag, lang):
    """The text for "{wind}" or "{precip}" from the latest summary (live_weather.summary)."""
    words = UI[lang]
    try:
        with open(LIVE_SUMMARY_FILE) as f:
            s = json.load(f)
        if time.time() - float(s["time"]) > LIVE_STALE_S:
            return live_summary(lang)              # "No new readings since ..."
        if tag == "{wind}":
            w = s["wind"]
            lo, hi = round(w["min"]), round(w["max"])
            if hi == 0:
                return words["wind_calm"]
            if w["from"] is None:
                return words["wind_mixed"].format(lo=lo, hi=hi)
            return words["wind_now"].format(lo=lo, hi=hi, frm=words["compass"][w["from"]])
        snow, rain = round(100 * s["precip"]["snow_share"]), round(100 * s["precip"]["rain_share"])
        key = "precip_both" if snow and rain else "precip_snow" if snow else "precip_rain" if rain else "precip_none"
        return words[key].format(snow=snow, rain=rain)
    except (OSError, ValueError, KeyError, TypeError, IndexError):
        return words["fc_none"] if tag == "{precip}" else words["live_none"]


def forecast_days():
    """The forecast's days from today on (live_weather.summary "week"), at most 7; [] if there is none."""
    try:
        with open(LIVE_SUMMARY_FILE) as f:
            week = json.load(f)["week"]
        today = time.strftime("%Y-%m-%d")
        return [d for d in week if d["date"] >= today and None not in (d["max"], d["min"])][:7]
    except (OSError, ValueError, KeyError, TypeError):
        return []


def mix(c0, c1, t):
    """The colour a fraction t (0 to 1) of the way from #rrggbb c0 to c1."""
    return "#" + "".join("%02x" % round(int(c0[k:k + 2], 16) * (1 - t) + int(c1[k:k + 2], 16) * t) for k in (1, 3, 5))


def temp_hex(f):
    """The map's colour for f °F (temp_rgb in scripts/live_temperature.py)."""
    for (t0, c0), (t1, c1) in zip(TEMP_STOPS, TEMP_STOPS[1:]):
        if f <= t1:
            break
    return mix(c0, c1, min(max((f - t0) / (t1 - t0), 0), 1))


def ink_on(bg):
    """Black or white text, whichever has more contrast on #rrggbb bg (WCAG relative luminance)."""
    srgb = [int(bg[k:k + 2], 16) / 255 for k in (1, 3, 5)]
    lum = sum(w * (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4) for w, c in zip((0.2126, 0.7152, 0.0722), srgb))
    return "#000000" if (lum + 0.05) / 0.05 >= 1.05 / (lum + 0.05) else "#ffffff"

APP_TITLE = "Nederland, Colorado"

# Loading screen: shown until NederlandMapper is listening for OSC (the last
# step of its startup), then the menu appears and the projector goes white.
MAPPER_WAIT_S = 90        # give up waiting and show the menu anyway after this
READY_GRACE_MS = 1000     # extra time for the mapper to draw its first frame

# Once the menu is up, check this often that the mapper is still listening. If it
# stops (crash, restart) a waiting screen is shown, and when it is back the
# current layer is sent again. (The layer is NOT re-sent on a timer, so a layer
# set by hand with a test command, or from a tablet, stays put.)
LINK_CHECK_MS = 1000

# Palette for the touchscreen UI.
BG = "#0f1513"
PANEL = "#1a2320"
TEXT = "#eef2ee"
MUTED = "#9aa8a2"


# --------------------------------------------------------------------------
# Minimal OSC sender (UDP). Encodes "/address ,i <int32>".
# --------------------------------------------------------------------------

def _osc_string(s: str) -> bytes:
    b = s.encode("ascii") + b"\x00"
    return b + b"\x00" * ((4 - len(b) % 4) % 4)


def osc_message(address: str, *ints: int) -> bytes:
    tags = "," + "i" * len(ints)
    payload = b"".join(struct.pack(">i", int(v)) for v in ints)
    return _osc_string(address) + _osc_string(tags) + payload


class MapperLink:
    """Fire-and-forget OSC link to NederlandMapper."""

    def __init__(self, host: str, port: int):
        self.addr = (host, port)
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    def set_layer(self, layer_id: int, play: bool = False) -> bool:
        """Show a view. play=True: also play its animation once (if it has one), then
        hold the picture. /play goes first and /layer after it, so a mapper that does
        not know /play still switches the picture."""
        try:
            if play:
                self.sock.sendto(osc_message("/play", layer_id), self.addr)
            self.sock.sendto(osc_message("/layer", layer_id), self.addr)
            return True
        except OSError as e:
            print(f"[controller] could not send /layer {layer_id}: {e}", file=sys.stderr)
            return False

    def set_muted(self, muted: bool) -> bool:
        """Silence (or bring back) the slide sounds."""
        try:
            self.sock.sendto(osc_message("/mute", 1 if muted else 0), self.addr)
            return True
        except OSError as e:
            print(f"[controller] could not send /mute: {e}", file=sys.stderr)
            return False

    def mapper_listening(self) -> bool:
        """True once something is listening on the OSC port on this Pi.
        Reads the kernel's UDP socket table instead of probing the port, so it
        can never get in the way of the mapper opening it."""
        if self.addr[0] not in ("127.0.0.1", "localhost", "::1"):
            return True  # mapper on another machine: can't check, assume ready
        port_hex = f":{self.addr[1]:04X}"
        for path in ("/proc/net/udp", "/proc/net/udp6"):
            try:
                with open(path) as f:
                    next(f, None)  # header line
                    for line in f:
                        fields = line.split()
                        if len(fields) > 1 and fields[1].upper().endswith(port_hex):
                            return True
            except OSError:
                continue
        return False


# --------------------------------------------------------------------------
# Screen detection: find the DSI panel's position on the X desktop so the
# controller lands on the touchscreen, not on the projector.
# --------------------------------------------------------------------------

def find_dsi_geometry():
    """Return (w, h, x, y) of the DSI output, or None if not found."""
    try:
        out = subprocess.run(["xrandr", "--listmonitors"], capture_output=True,
                             text=True, timeout=3).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    # Lines look like: " 0: +*DSI-1 800/154x480/86+0+0  DSI-1"
    for line in out.splitlines():
        m = re.search(r"(\d+)/\d+x(\d+)/\d+\+(\d+)\+(\d+)\s+(\S+)\s*$", line)
        if m and "DSI" in m.group(5).upper():
            w, h, x, y = (int(m.group(i)) for i in range(1, 5))
            return w, h, x, y
    return None


# --------------------------------------------------------------------------
# Mouse / keyboard detection. With both plugged in the controller is in
# "admin" mode (cursor + Exit button); with neither it's visitor-proof.
# --------------------------------------------------------------------------

INPUT_POLL_MS = 2000
TIMELINE_H = 150          # height of the glacier timeline under its slide's text
FIT_MIN_PX = 20      # slide text is never shrunk below this (px); keep slides short enough
SOURCES_PX = (24, 13)   # the Sources slide: preferred and smallest text size (px)

# A screen nobody has touched for this long goes back to the home screen, in
# DEFAULT_LANG, and the projector back to white, ready for the next visitor.
# 0 = never.
IDLE_RESET_S = 180

# Home menu (picture bars only since 2026-12-02; Tiles and Circles were removed): drop one per layer into the Desktop folder
# "Nederland Button Pictures" (not the projected layer images); a file's name must start with its layer number
# (1.jpg, "2 water.png" ...). Without one the bar shows a drawn placeholder.
BUTTON_PICS_DIR = os.environ.get("NEDERLAND_BUTTON_PICS") or os.path.expanduser("~/Desktop/Nederland Button Pictures")
LIVE_PICTURE = os.path.expanduser(
    "~/openFrameworks/apps/myApps/NederlandMapper/bin/data/layers/5_live_temperature.png")
PIC_EXTS = (".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp", ".tif", ".tiff")


def detect_mouse_keyboard():
    """Return (has_mouse, has_keyboard) from /proc/bus/input/devices.
    Mouse: a 'mouseN' handler plus relative X/Y motion (the touchscreen has a
    mouse handler but reports absolute positions; HDMI-CEC reports REL but has
    no mouse handler). Keyboard: key repeat + LEDs (rules out HDMI-CEC and
    media-key 'Consumer Control' devices)."""
    has_mouse = has_keyboard = False
    try:
        with open("/proc/bus/input/devices") as f:
            blocks = f.read().split("\n\n")
    except OSError:
        return False, False
    for block in blocks:
        handlers, ev, rel = "", 0, 0
        for line in block.splitlines():
            if line.startswith("H: Handlers="):
                handlers = line
            elif line.startswith("B: EV="):
                ev = int(line[6:].strip().split()[-1] or "0", 16)
            elif line.startswith("B: REL="):
                rel = int(line[7:].strip().split()[-1] or "0", 16)
        if re.search(r"\bmouse\d+", handlers) and rel & 0x3 == 0x3:
            has_mouse = True
        if "kbd" in handlers and ev & 0x120000 == 0x120000:  # EV_REP + EV_LED
            has_keyboard = True
    return has_mouse, has_keyboard


def parse_geometry(g: str):
    m = re.fullmatch(r"(\d+)x(\d+)\+(-?\d+)\+(-?\d+)", g.strip())
    if not m:
        raise argparse.ArgumentTypeError("geometry must look like 800x480+0+0")
    return tuple(int(v) for v in m.groups())


# --------------------------------------------------------------------------
# UI
# --------------------------------------------------------------------------

def find_button_picture(layer_id):
    """Newest usable picture in the Button Pictures folder whose name starts
    with the layer number (a second digit means another number, e.g. 10)."""
    try:
        names = os.listdir(BUTTON_PICS_DIR)
    except OSError:
        return None
    best = None
    for n in names:
        if n[:1] != str(layer_id) or n[1:2].isdigit() or n[:1] in ".~#":
            continue
        if not n.lower().endswith(PIC_EXTS):
            continue
        path = os.path.join(BUTTON_PICS_DIR, n)
        try:
            st = os.stat(path)
        except OSError:
            continue
        if st.st_size > 0 and (best is None or st.st_mtime > best[0]):
            best = (st.st_mtime, path)
    return best[1] if best else None


_thumb_cache = {}


def load_bar_photo(layer_id, w, h):
    """The layer's picture cropped to fill w x h with a dark fade at the bottom
    (for the title text), as a tk.PhotoImage, or None if there is no usable one."""
    if Image is None or w < 8 or h < 8:
        return None
    path = find_button_picture(layer_id)
    if path is None and layer_id == 5 and os.path.isfile(LIVE_PICTURE):
        path = LIVE_PICTURE     # no photo for the live layer: show the live map itself
    if path is None:
        return None
    try:
        # One entry per bar and size: a newer file (the live map every 15 min) replaces the old picture.
        key, stamp = (layer_id, w, h), (path, os.stat(path).st_mtime)
        if _thumb_cache.get(key, (None,))[0] != stamp:
            im = Image.open(path)
            im.draft("RGB", (w * 2, h * 2))
            im = ImageOps.exif_transpose(im).convert("RGB")
            im = ImageOps.fit(im, (w, h), Image.LANCZOS)
            fade = Image.new("L", (1, h), 0)
            for y in range(h):
                t = (y - h * 0.55) / (h * 0.45)
                fade.putpixel((0, y), int(200 * min(1.0, max(0.0, t))))
            im.paste(Image.new("RGB", (w, h), (8, 12, 10)), (0, 0), fade.resize((w, h)))
            buf = io.BytesIO()
            im.save(buf, "PNG")
            _thumb_cache[key] = (stamp, tk.PhotoImage(data=base64.b64encode(buf.getvalue())))
        return _thumb_cache[key][1]
    except Exception as e:   # corrupt / unreadable picture: fall back to the placeholder
        print(f"[controller] button picture {path}: {e}", file=sys.stderr)
        return None


class CanvasButton(tk.Canvas):
    """Touch button drawn on a canvas by draw(canvas, w, h, pressed); `hit` says
    whether a point counts as inside (circles ignore their corners)."""

    def __init__(self, master, draw, command, hit=None):
        super().__init__(master, bg=BG, highlightthickness=0, bd=0)
        self.draw_fn, self.command = draw, command
        self.hit = hit or (lambda x, y, w, h: 0 <= x <= w and 0 <= y <= h)
        self.pressed = False
        self.bind("<Configure>", lambda _e: self.redraw())
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<ButtonRelease-1>", self._release)

    def redraw(self):
        w, h = self.winfo_width(), self.winfo_height()
        if w < 4 or h < 4:
            return
        self.delete("all")
        self.draw_fn(self, w, h, self.pressed)

    def _press(self, e):
        if self.hit(e.x, e.y, self.winfo_width(), self.winfo_height()):
            self.pressed = True
            self.redraw()

    def _release(self, e):
        fire = self.pressed and self.hit(e.x, e.y, self.winfo_width(), self.winfo_height())
        self.pressed = False
        self.redraw()
        if fire:
            self.command()


class TouchTile(tk.Frame):
    """A big, finger-friendly button built from a Frame so it can be styled
    consistently (stock Tk buttons look dated and ignore some colours on Pi)."""

    def __init__(self, master, title, subtitle, accent, command, fonts, fit=None):
        super().__init__(master, bg=PANEL, highlightthickness=0, bd=0)
        self.pack_propagate(False)       # size comes from the grid, never from the text
        self.command = command
        self.accent = accent
        self._pressed = False

        self.stripe = tk.Frame(self, bg=accent, width=10)
        self.stripe.pack(side="left", fill="y")

        body = tk.Frame(self, bg=PANEL)
        body.pack(side="left", fill="both", expand=True, padx=(16, 12), pady=12)
        self._bg_widgets = [self, body]

        t = tk.Label(body, text=title, font=fonts["tile"], fg=TEXT, bg=PANEL,
                     anchor="w", justify="left")
        t.pack(fill="x")
        self._bg_widgets.append(t)
        self.title_lbl, self.sub_lbl = t, None
        if subtitle:
            s = tk.Label(body, text=subtitle, font=fonts["small"], fg=MUTED,
                         bg=PANEL, anchor="w", justify="left")
            s.pack(fill="x", pady=(4, 0))
            self._bg_widgets.append(s)
            self.sub_lbl = s
        # fit(w, h) -> (title font, subtitle font, wrap width) for this tile size.
        if fit is not None:
            self.bind("<Configure>", lambda e: self._apply_fit(fit(e.width, e.height)))

        for w in self._bg_widgets + [self.stripe]:
            w.bind("<ButtonPress-1>", self._on_press)
            w.bind("<ButtonRelease-1>", self._on_release)

    def _apply_fit(self, fitted):
        title_font, sub_font, wrap = fitted
        self.title_lbl.configure(font=title_font, wraplength=wrap)
        if self.sub_lbl is not None:
            self.sub_lbl.configure(font=sub_font, wraplength=wrap)

    def _set_bg(self, color):
        for w in self._bg_widgets:
            w.configure(bg=color)

    def _on_press(self, _e):
        self._pressed = True
        self._set_bg("#26332e")

    def _on_release(self, e):
        self._set_bg(PANEL)
        if not self._pressed:
            return
        self._pressed = False
        # Only fire if the finger lifted inside this tile.
        x, y = e.x_root - self.winfo_rootx(), e.y_root - self.winfo_rooty()
        if 0 <= x <= self.winfo_width() and 0 <= y <= self.winfo_height():
            self.command()


class ControllerApp:
    def __init__(self, root: tk.Tk, link: MapperLink, geometry, force_admin: bool):
        self.root = root
        self.link = link
        self.force_admin = force_admin
        w, h, x, y = geometry
        self.portrait = h > w
        self.width = w

        # Updated by _poll_input_devices(); start locked down.
        self.has_mouse = False
        self.admin = False
        self.muted = False       # slide sounds; back on when the exhibit resets itself
        self._exit_buttons = []

        root.title("Nederland Projection Control")
        root.configure(bg=BG, cursor="none")
        root.geometry(f"{w}x{h}+{x}+{y}")
        # Esc closes only in admin mode (it needs a keyboard anyway).
        root.bind("<Escape>", lambda _e: self.quit() if self.admin else None)

        # Scale fonts from the shorter screen edge so it reads well on any panel.
        unit = min(w, h)
        family = self.family = self._pick_family()
        self.fonts = {
            "title": tkfont.Font(family=family, size=-int(unit * 0.075), weight="bold"),
            "sub": tkfont.Font(family=family, size=-int(unit * 0.040)),
            "tile": tkfont.Font(family=family, size=-int(unit * 0.058), weight="bold"),
            "circle": tkfont.Font(family=family, size=-int(unit * 0.040), weight="bold"),
            "nav": tkfont.Font(family=family, size=-int(unit * 0.046), weight="bold"),
            "num": tkfont.Font(family=family, size=-int(unit * 0.040), weight="bold"),
            "small": tkfont.Font(family=family, size=-int(unit * 0.036)),
            "body": tkfont.Font(family=family, size=-int(unit * 0.064)),
            "head": tkfont.Font(family=family, size=-int(unit * 0.070), weight="bold"),
            "back": tkfont.Font(family=family, size=-int(unit * 0.052), weight="bold"),
            "status": tkfont.Font(family=family, size=-int(unit * 0.032)),
        }
        self.pad = max(10, int(unit * 0.025))
        # Top-bar buttons (Home, language, guide) are at least 48 px tall for fingers.
        self.tap_pady = max(self.pad // 2 + 2, (49 - self.fonts["nav"].metrics("linespace")) // 2)
        self.body_px = int(unit * 0.064)      # preferred size of the slide text (about 30 px)
        self.key_px = int(unit * 0.044)       # preferred size of map-key labels

        self.container = tk.Frame(root, bg=BG)
        self.container.pack(fill="both", expand=True)

        self.active = None            # the frame currently on screen
        self.current_layer = IDLE_LAYER
        self.link_ok = True
        self._resume_frame = None     # screen to return to after a reconnect
        self.lang = DEFAULT_LANG
        self._loading_text = self.ui("loading")
        self._fonts_px = {}           # (px, bold) -> Font, for text shrunk to fit
        self._fit_cache = {}          # _uniform_font() results: menu bars redraw on every tap
        self._text_px = {}            # (text, width, height, sizes) -> slide text size that fits
        self._panel_wh = None         # last known slide text box size, so a new slide fits at once
        self._measure = None          # hidden label used to size slide text off screen
        self._home_lang = None        # home screen controls, placed by _place_home_controls()
        self._dots = 0

        self.home = self._build_home()
        self.detail = None
        self.guide = None             # the staff guide frame while it is open
        self._guide_hold = None       # after() id of a long press on the home title

        # Show a loading screen until the mapper is up, then the menu.
        self.loading = self._build_loading()
        self._swap(self.loading)
        self._load_started = time.monotonic()
        self._dots = 0
        self._last_touch = time.monotonic()
        root.bind_all("<ButtonPress-1>", self._touched, add="+")
        self.root.after(5000, self._idle_check)
        self._poll_input_devices()
        self._wait_for_mapper()

    # ---- mouse / keyboard (admin) mode -------------------------------------

    def _poll_input_devices(self):
        mouse, keyboard = detect_mouse_keyboard()
        if self.force_admin:
            mouse = keyboard = True
        admin = mouse and keyboard
        if (mouse, admin) != (self.has_mouse, self.admin):
            self.has_mouse, self.admin = mouse, admin
            print(f"[controller] mouse={'yes' if mouse else 'no'} "
                  f"keyboard={'yes' if keyboard else 'no'} -> "
                  f"cursor {'shown' if mouse else 'hidden'}, "
                  f"Exit button {'shown' if admin else 'hidden'}", flush=True)
            self._apply_input_mode()
        self.root.after(INPUT_POLL_MS, self._poll_input_devices)

    def _apply_input_mode(self):
        cursor = "" if self.has_mouse else "none"
        self.root.configure(cursor=cursor)
        for w in self._cursor_widgets():
            try:
                w.configure(cursor=cursor if cursor == "none" else "arrow")
            except tk.TclError:
                pass
        for btn in list(self._exit_buttons):
            if not btn.winfo_exists():
                self._exit_buttons.remove(btn)
            elif self.admin:
                btn.place(relx=1.0, y=0, anchor="ne")
                btn.lift()
            else:
                btn.place_forget()
        self._place_home_controls()

    def _place_home_controls(self):
        """Home screen: Español/English alone in the top right corner. Exit and
        the staff guide are in a strip along the BOTTOM that exists only in
        admin mode, far from anything a visitor taps."""
        if self._home_lang is None or not self._home_lang.winfo_exists():
            return
        self._home_lang.lift()
        self._home_sub.configure(
            wraplength=self.width - 3 * self.pad - self._home_lang.winfo_reqwidth())
        if self.admin:
            self._home_exit.pack(side="left", before=self._home_guide_btn)
            self._home_guide_btn.pack(side="left", padx=(self.pad // 2, 0))
            self._admin_bar.pack(side="bottom", fill="x", padx=self.pad,
                                 pady=(0, self.pad), before=self.menu_body)
        else:
            self._admin_bar.pack_forget()

    def _cursor_widgets(self):
        """Widgets whose default cursor isn't inherited (e.g. Text)."""
        found, stack = [], [self.root]
        while stack:
            w = stack.pop()
            stack.extend(w.winfo_children())
            if isinstance(w, tk.Text):
                found.append(w)
        return found

    @staticmethod
    def _pick_family():
        available = set(tkfont.families())
        for fam in ("Inter", "Noto Sans", "DejaVu Sans", "Liberation Sans", "Helvetica"):
            if fam in available:
                return fam
        return "TkDefaultFont"

    # ---- screens -----------------------------------------------------------

    def ui(self, key):
        """A button/screen word in the current language."""
        return UI[self.lang].get(key) or UI["en"][key]

    def _lang_button(self, parent, pady):
        """Español / English toggle (shows the language it switches TO)."""
        btn = self._nav_button(parent, self.ui("switch_lang"), self._toggle_lang)
        btn.configure(font=self.fonts["nav"], pady=pady, padx=self.pad + 6,
                      highlightthickness=2, highlightbackground=MUTED, highlightcolor=MUTED)
        return btn

    def _sound_button(self, parent, pady):
        """Sound on / Sound off toggle for the slide sounds (shows the current state)."""
        btn = self._nav_button(parent, "", None)
        btn.configure(font=self.fonts["nav"], pady=pady, padx=self.pad + 6,
                      highlightthickness=2, highlightbackground=MUTED, highlightcolor=MUTED)

        def show():
            btn.configure(text=self.ui("sound_off" if self.muted else "sound_on"),
                          fg=MUTED if self.muted else TEXT)

        def toggle():
            self._set_muted(not self.muted)
            show()

        btn.command = toggle
        show()
        return btn

    def _set_muted(self, muted):
        self.muted = muted
        print(f"[controller] sound {'off' if muted else 'on'}", flush=True)
        self.link.set_muted(muted)

    def _toggle_lang(self):
        self._set_lang(LANGS[(LANGS.index(self.lang) + 1) % len(LANGS)])

    def _set_lang(self, lang):
        if lang == self.lang:
            return
        self.lang = lang
        print(f"[controller] language -> {self.lang}", flush=True)
        on_home = self.active is self.home
        old_home = self.home
        self.home = self._build_home()
        old_home.destroy()
        self._place_home_controls()
        if self.detail is not None and self.detail.winfo_exists():
            layer, page = self.detail.layer, self.detail.page
            timeline = self.detail.timeline
            resume = (timeline.year(), timeline.playing) if timeline is not None else None
            self.detail.destroy()
            self.detail = self._build_detail(layer, page, resume)   # same slide, same picture
            self._swap(self.detail)
        elif on_home:
            self._swap(self.home)
        if not self.has_mouse:
            self._apply_input_mode()

    # ---- back to the start when nobody is there --------------------------------

    def _touched(self, _event=None):
        self._last_touch = time.monotonic()

    def _idle_check(self):
        now = time.monotonic()
        if (self.guide is not None and GUIDE_TIMEOUT_S and self.loading is None
                and now - self._last_touch > GUIDE_TIMEOUT_S):
            print(f"[controller] staff guide untouched for {GUIDE_TIMEOUT_S}s: "
                  "starting the exhibit", flush=True)
            self.show_home(send=True)
            self._last_touch = now
        elif (IDLE_RESET_S and self.loading is None and now - self._last_touch > IDLE_RESET_S
                and (self.detail is not None or self.lang != DEFAULT_LANG or self.muted)):
            print(f"[controller] untouched for {IDLE_RESET_S}s: back to the home screen", flush=True)
            self.show_home(send=True)
            self._set_lang(DEFAULT_LANG)
            if self.muted:
                self._set_muted(False)
            self._last_touch = now
        self.root.after(5000, self._idle_check)

    # ---- fitting text ----------------------------------------------------------

    def _font(self, px, bold=False):
        key = (px, bold)
        if key not in self._fonts_px:
            self._fonts_px[key] = tkfont.Font(family=self.family, size=-px,
                                              weight="bold" if bold else "normal")
        return self._fonts_px[key]

    @staticmethod
    def _wrapped_lines(text, font, width):
        """How many lines `text` takes when word-wrapped at `width` px."""
        lines = 0
        for para in text.split("\n"):
            lines += 1
            line = ""
            for word in para.split():
                trial = f"{line} {word}" if line else word
                if line and font.measure(trial) > width:
                    lines += 1
                    line = word
                else:
                    line = trial
        return lines

    def _fits(self, text, font, max_w, max_h):
        widest = max((font.measure(w) for w in text.split()), default=0)
        return widest <= max_w and self._wrapped_lines(text, font, max_w) * font.metrics("linespace") <= max_h

    def _uniform_font(self, texts, max_w, max_h, start_px, min_px=12):
        """Largest bold font (<= start_px) in which EVERY text fits the box
        without breaking a word, so all buttons of a menu share one size."""
        key = (tuple(texts), max_w, max_h, start_px, min_px)
        if key not in self._fit_cache:
            self._fit_cache[key] = next((self._font(px, True) for px in range(start_px, min_px, -1)
                                         if all(self._fits(t, self._font(px, True), max_w, max_h) for t in texts)),
                                        self._font(min_px, True))
        return self._fit_cache[key]

    def _slide_text_px(self, text, w, h, sizes, layer):
        """Largest slide text size (px) in sizes=(first, smallest) at which `text`
        wrapped at w is no taller than h. Measured on a label that is never shown."""
        key = (text, w, h, sizes)
        if key in self._text_px:
            return self._text_px[key]
        if self._measure is None:
            mfont = tkfont.Font(font=self.fonts["body"])
            self._measure = (tk.Label(self.root, font=mfont, justify="left", anchor="nw"), mfont)
        lbl, mfont = self._measure
        lbl.configure(text=text, wraplength=w)
        first, smallest = sizes
        for px in range(first, smallest - 1, -1):
            mfont.configure(size=-px)
            lbl.update_idletasks()
            if lbl.winfo_reqheight() <= h:
                break
        else:
            print(f"[controller] slide text does not fit even at {smallest}px: "
                  f"{layer['title']['en']!r} / {text[:40]!r}", file=sys.stderr)
        self._text_px[key] = px
        return px

    def _fixed_heading(self, frame):
        """A slide heading in a row of fixed height. A long heading is set smaller to stay on
        one line; without the fixed row that would change the height of the text box below,
        and the slide text would be sized again after it was already on screen."""
        row = tk.Frame(frame, bg=BG)
        row.pack(fill="x", padx=self.pad, pady=(self.pad // 2, self.pad // 2))
        heading = tk.Label(row, font=self.fonts["head"], fg=TEXT, bg=BG, anchor="w", justify="left", text="Ag")
        row.configure(height=heading.winfo_reqheight())
        row.pack_propagate(False)
        heading.pack(fill="both", expand=True)
        return heading

    def _header(self, parent, title, subtitle, accent=None, exit_button=False):
        hdr = tk.Frame(parent, bg=BG)
        hdr.pack(fill="x", padx=self.pad, pady=(self.pad, self.pad // 2))
        if accent:
            tk.Frame(hdr, bg=accent, height=6).pack(fill="x", pady=(0, self.pad // 2))
        if exit_button:
            # Placed (not packed) so it can appear/disappear with the mouse
            # and keyboard without shifting the title.
            btn = self._exit_button(hdr)
            self._exit_buttons.append(btn)
            if self.admin:
                btn.place(relx=1.0, y=0, anchor="ne")
        tk.Label(hdr, text=title, font=self.fonts["title"], fg=TEXT, bg=BG,
                 anchor="w", justify="left").pack(fill="x")
        if subtitle:
            tk.Label(hdr, text=subtitle, font=self.fonts["sub"], fg=MUTED, bg=BG,
                     anchor="w", justify="left").pack(fill="x")
        return hdr

    def _exit_button(self, parent):
        """Touch button that closes the controller (temporary, for setup)."""
        btn = tk.Label(parent, text="✕  Exit", font=self.fonts["num"], fg=TEXT,
                       bg=PANEL, padx=self.pad * 2, pady=self.tap_pady)
        state = {"pressed": False}

        def press(_e):
            state["pressed"] = True
            btn.configure(bg="#26332e")

        def release(e):
            btn.configure(bg=PANEL)
            if state["pressed"] and 0 <= e.x <= btn.winfo_width() and 0 <= e.y <= btn.winfo_height():
                self.quit()
            state["pressed"] = False

        btn.bind("<ButtonPress-1>", press)
        btn.bind("<ButtonRelease-1>", release)
        return btn

    # ---- menu layouts --------------------------------------------------------

    def _build_home(self):
        frame = tk.Frame(self.container, bg=BG)
        hdr = self._header(frame, APP_TITLE, self.ui("subtitle"))
        self._home_sub = hdr.pack_slaves()[-1]
        title = hdr.pack_slaves()[-2]
        title.bind("<ButtonPress-1>", self._guide_hold_start)
        title.bind("<ButtonRelease-1>", self._guide_hold_cancel)
        # Español / English: alone in the top right corner.
        self._home_lang = self._lang_button(hdr, pady=self.tap_pady)
        self._home_lang.place(relx=1.0, y=0, anchor="ne")

        # Admin strip along the bottom (mouse + keyboard plugged in): Exit and
        # the staff guide. Packed by _place_home_controls().
        self._admin_bar = tk.Frame(frame, bg=BG)
        self._home_exit = self._exit_button(self._admin_bar)
        guide_btn = tk.Label(self._admin_bar, text="?  Staff guide", font=self.fonts["num"], fg=TEXT,
                             bg=PANEL, padx=self.pad * 2, pady=self.tap_pady)
        guide_btn.pack(side="left", padx=(self.pad // 2, 0))
        guide_btn.bind("<ButtonRelease-1>", lambda e: self.show_guide()
                       if 0 <= e.x <= e.widget.winfo_width() and 0 <= e.y <= e.widget.winfo_height() else None)
        self._home_guide_btn = guide_btn
        self.menu_body = tk.Frame(frame, bg=BG)
        self.menu_body.pack(fill="both", expand=True, padx=self.pad, pady=(0, self.pad))
        self._populate_menu()
        self._place_home_controls()
        return frame

    def _populate_menu(self):
        for child in self.menu_body.winfo_children():
            child.destroy()
        self._menu_bars()
        if not self.has_mouse:
            self._apply_input_mode()

    def _menu_grid(self, cols):
        """Set up `cols` equal columns (each made of 2 half-columns so a short
        last row can be centred). Returns place(widget, index, **grid_opts)."""
        # Clear what the previous layout set, or its extra columns keep claiming space.
        for i in range(2 * len(LAYERS) + 2):
            self.menu_body.columnconfigure(i, weight=0, uniform="", minsize=0)
            self.menu_body.rowconfigure(i, weight=0, uniform="", minsize=0)
        for c in range(2 * cols):
            self.menu_body.columnconfigure(c, weight=1, uniform="col")
        n = len(LAYERS)
        rows = (n + cols - 1) // cols
        for r in range(rows):
            self.menu_body.rowconfigure(r, weight=1, uniform="row")

        def place(widget, i, **opts):
            r, c = divmod(i, cols)
            in_row = min(cols, n - r * cols)
            widget.grid(row=r, column=2 * c + (cols - in_row), columnspan=2, sticky="nsew", **opts)
        return place

    def _menu_bars(self):
        # Tall bars side by side, each with its picture and the name on top of it.
        place = self._menu_grid(len(LAYERS))
        titles = [tr(L, "title", self.lang) for L in LAYERS]
        for i, layer in enumerate(LAYERS):
            def draw(cv, w, h, pressed, layer=layer):
                title = tr(layer, "title", self.lang)
                font = self._uniform_font(titles, w - self.pad * 2, h * 0.3, -self.fonts["circle"].cget("size"))
                photo = load_bar_photo(layer["id"], w, h)
                if photo is not None:
                    cv.photo = photo          # keep a reference
                    cv.create_image(0, 0, image=photo, anchor="nw")
                else:
                    self._draw_placeholder_scene(cv, w, h, layer["color"], layer["id"])
                cv.create_rectangle(0, 0, w, max(8, int(h * 0.025)), fill=layer["color"], width=0)
                cv.create_text(w / 2, h - self.pad, text=title, font=font,
                               fill=TEXT, width=w - self.pad * 2, anchor="s", justify="center")
                if pressed:
                    cv.create_rectangle(3, 3, w - 3, h - 3, outline=TEXT, width=6)

            btn = CanvasButton(self.menu_body, draw, lambda L=layer: self.show_detail(L))
            place(btn, i, padx=self.pad // 3)

    @staticmethod
    def _draw_placeholder_scene(cv, w, h, color, seed=0):
        """Stand-in until a real picture is in the Button Pictures folder:
        layered ridgelines in the layer's colour."""
        cv.create_rectangle(0, 0, w, h, fill="#141c19", width=0)
        rgb = [int(color[k:k + 2], 16) for k in (1, 3, 5)]
        ridges = [(0.45, 0.30, 0.55), (0.60, 0.22, 0.40), (0.75, 0.15, 0.25)]
        for base, amp, mix in ridges:
            c = "#%02x%02x%02x" % tuple(int(20 + (v - 20) * mix) for v in rgb)
            pts = [0, h]
            steps = 8
            for k in range(steps + 1):
                x = w * k / steps
                y = h * base - h * amp * (0.5 + 0.5 * ((k * 5 + int(base * 10) + seed * 3) % 7) / 6) * (1 - abs(k / steps - 0.5))
                pts += [x, y]
            pts += [w, h]
            cv.create_polygon(*pts, fill=c, width=0)

    def _build_loading(self):
        frame = tk.Frame(self.container, bg=BG)
        self._header(frame, APP_TITLE, None, exit_button=True)
        mid = tk.Frame(frame, bg=BG)
        mid.pack(expand=True)
        self.loading_label = tk.Label(mid, text=self._loading_text, font=self.fonts["tile"],
                                      fg=TEXT, bg=BG, width=len(self._loading_text) + 3,
                                      anchor="w")
        self.loading_label.pack()
        tk.Label(mid, text=self.ui("loading_sub"),
                 font=self.fonts["sub"], fg=MUTED, bg=BG).pack(pady=(self.pad // 2, 0))
        return frame

    def _wait_for_mapper(self):
        if self.link.mapper_listening():
            self.root.after(READY_GRACE_MS, self._finish_loading)
            return
        if time.monotonic() - self._load_started > MAPPER_WAIT_S:
            print(f"[controller] mapper not listening after {MAPPER_WAIT_S}s; "
                  "showing the menu anyway", file=sys.stderr)
            self._finish_loading()
            return
        self._dots = (self._dots + 1) % 4
        self.loading_label.configure(text=self._loading_text + "." * self._dots)
        self.root.after(400, self._wait_for_mapper)

    def _finish_loading(self):
        if self.loading is not None:
            self.loading.destroy()
            self.loading = None
        print(f"[controller] mapper ready after "
              f"{time.monotonic() - self._load_started:.1f}s; showing "
              f"{'the staff guide' if GUIDE_AT_LAUNCH else 'menu'}", flush=True)
        self.show_home(send=True)
        if GUIDE_AT_LAUNCH:
            self.show_guide()
        self.link_ok = self.link.mapper_listening()
        self.root.after(LINK_CHECK_MS, self._watch_link)

    # ---- keeping the projector in step -------------------------------------

    def _watch_link(self):
        """If the mapper stops listening (crash, restart), show a waiting
        screen instead of buttons that do nothing; bring the menu back when
        it returns."""
        listening = self.link.mapper_listening()
        if listening and not self.link_ok:
            self.link_ok = True
            print("[controller] mapper is back", flush=True)
            self._end_reconnecting()
            self.link.set_layer(self.current_layer)
            self.link.set_muted(self.muted)
        elif not listening and self.link_ok:
            self.link_ok = False
            print("[controller] mapper stopped listening; waiting for it", flush=True)
            self._show_reconnecting()
        self.root.after(LINK_CHECK_MS, self._watch_link)

    def _show_reconnecting(self):
        if self.loading is not None:
            return
        self._resume_frame = self.active
        self._loading_text = self.ui("reconnect")
        self._dots = 0
        self.loading = self._build_loading()
        self._swap(self.loading)
        self._animate_reconnect()

    def _animate_reconnect(self):
        if self.loading is None or self.link_ok:
            return
        self._dots = (self._dots + 1) % 4
        self.loading_label.configure(text=self._loading_text + "." * self._dots)
        self.root.after(400, self._animate_reconnect)

    def _end_reconnecting(self):
        if self.loading is None:
            return
        self.loading.destroy()
        self.loading = None
        frame, self._resume_frame = self._resume_frame, None
        if frame is None or not frame.winfo_exists():
            frame = self.home
        self._swap(frame)

    def _nav_button(self, parent, text, command):
        """Big touch button for page navigation; `command` may be None (dimmed)."""
        btn = tk.Label(parent, text=text, font=self.fonts["nav"], fg=TEXT, bg=PANEL,
                       padx=self.pad * 2, pady=self.pad)
        state = {"pressed": False}

        def press(_e):
            state["pressed"] = True
            if btn.command is not None:
                btn.configure(bg="#26332e")

        def release(e):
            btn.configure(bg=btn.base_bg)
            if (state["pressed"] and btn.command is not None
                    and 0 <= e.x <= btn.winfo_width() and 0 <= e.y <= btn.winfo_height()):
                btn.command()
            state["pressed"] = False

        btn.base_bg, btn.command = PANEL, command
        btn.bind("<ButtonPress-1>", press)
        btn.bind("<ButtonRelease-1>", release)
        return btn

    # ---- map key ------------------------------------------------------------------

    @staticmethod
    def _draw_swatch(cv, x, y, w, h, item):
        """One key sample: a filled box, a line, dashes, stripes, a dot or an outlined area."""
        color, style = item.get("color", "#ffffff"), item.get("style", "solid")
        edge = "#3a4742"
        if style in ("line", "dash"):
            cv.create_rectangle(x, y, x + w, y + h, fill="#000000", outline=edge)
            cv.create_line(x + 4, y + h / 2, x + w - 4, y + h / 2, fill=color, width=max(3, h // 5),
                           dash=(7, 5) if style == "dash" else None)
        elif style == "dot":
            cv.create_rectangle(x, y, x + w, y + h, fill="#000000", outline=edge)
            r = max(4, h // 2 - 4)
            cv.create_oval(x + w / 2 - r, y + h / 2 - r, x + w / 2 + r, y + h / 2 + r,
                           fill=color, outline="#ffffff", width=2)
        elif style == "outline":
            cv.create_rectangle(x, y, x + w, y + h, fill="#000000", outline=edge)
            cv.create_rectangle(x + 3, y + 3, x + w - 3, y + h - 3, outline=color, width=3)
        elif style == "outline_fill":
            cv.create_rectangle(x, y, x + w, y + h, fill=color, outline="#c8f0ff", width=3)
        elif style == "hatch":
            cv.create_rectangle(x, y, x + w, y + h, fill="#000000", outline=edge)
            angle = int(item.get("angle", 45)) % 180
            step, lw = max(7, h // 3), max(2, h // 9)
            if angle == 0:                                  # vertical stripes
                for k in range(int(x + step / 2), int(x + w), step):
                    cv.create_line(k, y + 1, k, y + h, fill=color, width=lw)
            elif angle == 90:                               # horizontal stripes
                for k in range(int(y + step / 2), int(y + h), step):
                    cv.create_line(x + 1, k, x + w, k, fill=color, width=lw)
            else:                                           # diagonals, clipped to the box
                up = angle < 90                             # 45: rising to the right
                for k in range(-h, w, step):
                    x0, x1 = max(k, 0), min(k + h, w)
                    if x1 <= x0:
                        continue
                    if up:
                        cv.create_line(x + x0, y + h - (x0 - k), x + x1, y + h - (x1 - k), fill=color, width=lw)
                    else:
                        cv.create_line(x + x0, y + (x0 - k), x + x1, y + (x1 - k), fill=color, width=lw)
        else:
            cv.create_rectangle(x, y, x + w, y + h, fill=color, outline=edge)

    @staticmethod
    def _key_grid(n):
        """(columns, rows) for a key of n entries."""
        cols = 1 if n == 1 else 2 if n <= 4 else 3 if n <= 6 else 2
        return cols, -(-n // cols)

    def _key_height(self, items):
        """Height of the key strip under a slide's text."""
        style = items[0].get("style")
        rows = 2 if style == "gradient" else 4.5 if style == "calendar" else self._key_grid(len(items))[1]
        return int(rows * int(self.key_px * 1.75))

    def _draw_key(self, cv, items):
        """Draw a map key on canvas `cv`, sized to fit it: samples + names."""
        cv.delete("all")
        w, h = cv.winfo_width(), cv.winfo_height()
        if not items or w < 80 or h < 16:
            return
        labels = [it.get(self.lang) or it.get("en", "") for it in items]
        if items[0].get("style") == "gradient":
            self._draw_gradient_key(cv, w, h, items, labels)
            return
        if items[0].get("style") == "calendar":
            self._draw_calendar(cv, w, h, items[0]["color"])
            return
        cols, rows = self._key_grid(len(items))
        row_h = min(int(self.key_px * 2.0), h // rows)
        sw_w, sw_h = int(row_h * 1.4), max(8, row_h - 10)
        gap = self.pad
        # short keys read across, the long one (two tall columns) reads down
        cells = [divmod(i, cols) if rows <= 2 else divmod(i, rows)[::-1] for i in range(len(items))]
        for px in range(self.key_px, 11, -1):               # one size for every label
            font = self._font(px)
            col_w = [max(font.measure(t) for t, (_r, c) in zip(labels, cells) if c == k) + sw_w + 2 * gap
                     for k in range(cols)]
            if font.metrics("linespace") <= row_h and sum(col_w) <= w:
                break
        if max(col_w) <= w // cols:                          # equal columns unless a long label needs more
            col_w = [w // cols] * cols
        for it, label, (r, c) in zip(items, labels, cells):
            x, y = sum(col_w[:c]), r * row_h
            self._draw_swatch(cv, x, y + (row_h - sw_h) // 2, sw_w, sw_h, it)
            cv.create_text(x + sw_w + gap, y + row_h // 2, text=label, font=font,
                           fill=TEXT, anchor="w")

    def _draw_gradient_key(self, cv, w, h, items, labels):
        """A colour bar blending evenly spaced stops, with each stop's label under it."""
        stops = [it["color"] for it in items]
        bar_h, font = h // 2 - 4, self._font(self.key_px)
        for x in range(w):
            f = x / max(1, w - 1) * (len(stops) - 1)
            i = min(int(f), len(stops) - 2)
            cv.create_line(x, 0, x, bar_h, fill=mix(stops[i], stops[i + 1], f - i))
        for i, label in enumerate(labels):
            x = i * (w - 1) / (len(labels) - 1)
            cv.create_text(x, bar_h + 4, text=label, font=font, fill=TEXT,
                           anchor="nw" if i == 0 else "ne" if i == len(labels) - 1 else "n")

    def _draw_calendar(self, cv, w, h, accent):
        """The forecast for Nederland, one column a day: the day, its high and its low in boxes of
        the map's colour for that temperature, then its snow or rain. Today's name is in `accent`."""
        words, days = UI[self.lang], forecast_days()
        if not days:
            cv.create_text(w // 2, h // 2, text=words["fc_none"], font=self._font(self.key_px), fill=TEXT)
            return
        gap = max(4, self.pad // 2)
        col = (w + gap) / 7                       # 7 columns even when fewer days are left
        name_h, box_h = int(h * 0.16), int(h * 0.27)
        precip_y = name_h + 2 * box_h + gap + (h - name_h - 2 * box_h - gap) // 2
        notes = []
        for d in days:
            if (d["snow"] or 0) >= 0.1:
                notes.append(words["cal_snow"].format(snow=f"{round(d['snow'], 1):g}"))
            else:
                notes.append(words["cal_rain"] if (d["rain"] or 0) >= 0.01 else "")

        def fit(texts, px, bold=False):
            """One size for a whole row: the largest, down to 12 px, at which every column's text fits."""
            for p in range(px, 11, -1):
                font = self._font(p, bold)
                if all(font.measure(t) <= col - gap - 6 for t in texts):
                    break
            return font

        num_font = fit([f"{round(d[k])}°F" for d in days for k in ("max", "min")], int(box_h * 0.62), True)
        name_font = fit([words["today"]] + words["days"], self.key_px, True)
        note_font = fit([line for n in notes for line in n.split("\n")], self.key_px - 2)
        today = time.strftime("%Y-%m-%d")
        for i, (d, note) in enumerate(zip(days, notes)):
            x0, x1 = round(i * col), round(i * col + col - gap)
            cx = (x0 + x1) // 2
            name = words["today"] if d["date"] == today else words["days"][time.strptime(d["date"], "%Y-%m-%d").tm_wday]
            cv.create_text(cx, name_h // 2, text=name, font=name_font, fill=accent if d["date"] == today else TEXT)
            for row, k in enumerate(("max", "min")):     # high on top, low underneath
                t = round(d[k])
                y0 = name_h + row * (box_h + 2)
                cv.create_rectangle(x0, y0, x1, y0 + box_h, fill=temp_hex(t), width=0)
                cv.create_text(cx, y0 + box_h // 2, text=f"{t}°F", font=num_font, fill=ink_on(temp_hex(t)))
            if note:
                cv.create_text(cx, precip_y, text=note, font=note_font, fill=TEXT, justify="center")

    # ---- a topic: slides ------------------------------------------------------------

    def _project(self, view, play=False):
        """Project `view` unless it is already up (re-sent if the projector restarts).
        play=True: its animation plays once (only when a visitor moves forward)."""
        if view != self.current_layer:
            self.current_layer = view
            self.link.set_layer(view, play=play)

    def _build_detail(self, layer, start_page=0, timeline_resume=None):
        """The slides of one topic. Layout, top to bottom: Home (left) / topic
        name / language (right); the slide's heading; its text with the key of
        that slide underneath; Back / progress dots / Next."""
        lang = self.lang
        frame = tk.Frame(self.container, bg=BG)
        frame.layer, frame.page = layer, start_page
        frame.timeline = None            # GlacierTimeline while its slide is up
        color = layer["color"]
        slides = layer["slides"]
        sources = layer.get("sources") or {}
        total = len(slides) + (1 if sources else 0)

        # Top bar. Home and the language button are at opposite ends.
        top = tk.Frame(frame, bg=BG)
        top.pack(fill="x", padx=self.pad, pady=(self.pad, 0))
        home = self._nav_button(top, self.ui("home"), lambda: self.show_home(send=True))
        home.configure(pady=self.tap_pady, padx=self.pad + 6)
        home.pack(side="left")
        lang_btn = self._lang_button(top, pady=self.tap_pady)
        lang_btn.pack(side="right")
        sound_btn = self._sound_button(top, pady=self.tap_pady)
        sound_btn.pack(side="right", padx=(0, self.pad // 2))
        title_text = tr(layer, "title", lang)
        room = (self.width - 6 * self.pad - home.winfo_reqwidth() - lang_btn.winfo_reqwidth()
                - max(self.fonts["nav"].measure(self.ui(k)) for k in ("sound_on", "sound_off")) - 2 * (self.pad + 6))
        for px in range(-self.fonts["nav"].cget("size"), 12, -1):
            if self._font(px, True).measure(title_text) <= room:
                break
        tk.Label(top, text=title_text, font=self._font(px, True), fg=color, bg=BG).pack(
            side="left", fill="x", expand=True)
        tk.Frame(frame, bg=color, height=5).pack(fill="x", padx=self.pad, pady=(self.pad // 2, 0))

        # Back / dots / Next pinned to the bottom. Next is the coloured one.
        bar = tk.Frame(frame, bg=BG)
        bar.pack(side="bottom", fill="x", padx=self.pad, pady=self.pad)
        bar.columnconfigure(1, weight=1)
        prev_btn = self._nav_button(bar, self.ui("prev"), None)
        next_btn = self._nav_button(bar, self.ui("next"), None)
        widest = max(self.fonts["nav"].measure(self.ui(k)) for k in ("prev", "next", "to_sources", "done"))
        for b in (prev_btn, next_btn):
            b.configure(pady=self.pad + 2, padx=0)
        dots = tk.Label(bar, font=self.fonts["nav"], fg=color, bg=BG)
        prev_btn.grid(row=0, column=0, sticky="w", ipadx=(widest - self.fonts["nav"].measure(self.ui("prev"))) // 2 + 2 * self.pad)
        dots.grid(row=0, column=1)
        next_btn.grid(row=0, column=2, sticky="e")
        next_btn.base_bg = color
        next_btn.configure(bg=color, fg="#0b100e")

        heading = self._fixed_heading(frame)
        panel = tk.Frame(frame, bg=PANEL)
        panel.pack(fill="both", expand=True, padx=self.pad)
        panel.pack_propagate(False)
        body_font = tkfont.Font(font=self.fonts["body"])
        txt = tk.Label(panel, font=body_font, fg=TEXT, bg=PANEL, anchor="nw", justify="left")
        key_cv = tk.Canvas(panel, bg=PANEL, highlightthickness=0, bd=0, height=10)
        state = {"key": [], "sizes": (self.body_px, FIT_MIN_PX), "has_text": True}
        key_cv.bind("<Configure>", lambda _e: self._draw_key(key_cv, state["key"]))

        def fit(_event=None):
            """Show the slide text at the largest size at which it all fits (no
            scrolling). The size is found on a hidden label and remembered, so the
            visible text appears once at its final size and never shrinks live."""
            if not state["has_text"]:
                return
            pw, ph = panel.winfo_width(), panel.winfo_height()
            if pw >= 100 and ph >= 100:
                self._panel_wh = (pw, ph)
            elif self._panel_wh:
                pw, ph = self._panel_wh            # not laid out yet: same size as last time
            else:
                return                             # first slide ever: wait for <Configure>
            w = pw - 2 * self.pad
            h = ph - 2 * self.pad
            if frame.timeline is not None:
                h -= TIMELINE_H + self.pad
            elif state["key"]:
                h -= self._key_height(state["key"]) + self.pad
            if w < 50 or h < 30:
                return
            px = self._slide_text_px(state["body"], w, h, state["sizes"], layer)
            if frame.fit_px != px or txt.cget("text") != state["body"]:
                body_font.configure(size=-px)
                txt.configure(wraplength=w, text=state["body"])
            frame.fit_px = px
        frame.fit_px = None
        panel.bind("<Configure>", fit)

        def show_page(i):
            forward = i >= frame.page            # Next, or opening the topic; Back shows the finished picture
            frame.page = i
            if frame.timeline is not None:
                frame.timeline.destroy()                 # stops its timer too
                frame.timeline = None
            start_year, playing = show_page.resume or (None, True)   # set by a language switch
            show_page.resume = None
            if i >= len(slides):
                head = self.ui("sources")
                lines = [s.get(lang) or s["en"] for s in sources.get("from") or []]
                sites = ["{} ({})".format(*(s.get(lang) or s["en"]).rsplit(": ", 1)) for s in sources.get("more") or []]
                if sites:                       # on one line, so the whole slide can be larger
                    lines.append(f"{self.ui('sources_more')}: {'; '.join(sites)}.")
                body = "\n".join("•  " + line for line in lines)
                key, sizes = [], SOURCES_PX
            else:
                slide = slides[i]
                # Project this slide's picture (not sent again if it is already up,
                # so switching language does not touch the projector). An animated
                # timeline sends the view of the year it opens on itself.
                if slide.get("timeline") == "arapaho":
                    frame.timeline = GlacierTimeline(
                        panel, lang=lang, on_view=self._project, start_year=start_year, autoplay=playing,
                        height=TIMELINE_H,
                        theme={"bg": PANEL, "fg": TEXT, "muted": MUTED, "accent": color,
                               "button": BG, "font": self.family})
                    frame.timeline.pack_propagate(False)
                else:
                    self._project(slide["view"], play=forward)
                head = slide["head"].get(lang) or slide["head"]["en"]
                body = slide.get("text")
                if body is not None:
                    body = body.get(lang) or body["en"]
                    if "{now}" in body:
                        body = body.replace("{now}", live_summary(lang))
                    for tag in ("{wind}", "{precip}"):
                        if tag in body:
                            body = body.replace(tag, weather_text(tag, lang))
                key, sizes = slide.get("key") or [], (self.body_px, FIT_MIN_PX)
            state.update(key=key, sizes=sizes, has_text=body is not None, body=body or "")

            for px in range(-self.fonts["head"].cget("size"), 17, -1):   # heading on one line
                if self._font(px, True).measure(head) <= self.width - 2 * self.pad:
                    break
            heading.configure(text=head, font=self._font(px, True))

            txt.pack_forget()
            key_cv.pack_forget()
            if body is None:                                   # a slide that is only a key
                key_cv.pack(fill="both", expand=True, padx=self.pad, pady=self.pad)
            else:
                if frame.timeline is not None:                 # takes the key's place
                    frame.timeline.pack(side="bottom", fill="x", padx=self.pad, pady=(0, self.pad))
                elif key:
                    key_cv.configure(height=self._key_height(key))
                    key_cv.pack(side="bottom", fill="x", padx=self.pad, pady=(0, self.pad))
                txt.configure(text="")                 # fit() puts it in at its final size
                frame.fit_px = None
                txt.pack(fill="both", expand=True, padx=self.pad, pady=self.pad)
                fit()
            self.root.after_idle(lambda: key_cv.winfo_exists() and self._draw_key(key_cv, state["key"]))

            last = i == total - 1
            dots.configure(text="  ".join("●" if k == i else "○" for k in range(total)))
            prev_btn.command = (lambda: show_page(i - 1)) if i > 0 else None
            prev_btn.base_bg = PANEL if i > 0 else BG      # first slide: no Back button
            prev_btn.configure(fg=TEXT if i > 0 else BG, bg=prev_btn.base_bg)
            next_btn.command = (lambda: show_page(i + 1)) if not last else (lambda: self.show_home(send=True))
            label = "done" if last else "to_sources" if (sources and i == len(slides) - 1) else "next"
            next_btn.configure(text=self.ui(label))
            next_btn.grid_configure(ipadx=(widest - self.fonts["nav"].measure(self.ui(label))) // 2 + 2 * self.pad)

        show_page.resume = timeline_resume
        show_page(max(0, min(start_page, total - 1)))
        return frame

    # ---- staff guide (staff_guide.py) -------------------------------------------

    def _guide_hold_start(self, _e):
        self._guide_hold_cancel()
        self._guide_hold = self.root.after(GUIDE_HOLD_MS, self._guide_hold_fire)

    def _guide_hold_cancel(self, _e=None):
        if self._guide_hold is not None:
            self.root.after_cancel(self._guide_hold)
            self._guide_hold = None

    def _guide_hold_fire(self):
        self._guide_hold = None
        if self.active is self.home:
            print("[controller] staff guide opened by holding the title", flush=True)
            self.show_guide()

    def show_guide(self, part=None, page=0):
        """Open the staff guide: its contents page, or `part` at `page`."""
        if self.detail is not None:
            self.detail.destroy()
            self.detail = None
        if self.guide is not None:
            self.guide.destroy()
        self.guide = self._build_guide(part, page)
        self._swap(self.guide)
        self._last_touch = time.monotonic()
        if self.current_layer != IDLE_LAYER:         # model plain white while staff read
            self.current_layer = IDLE_LAYER
            self.link.set_layer(IDLE_LAYER)

    def _guide_button(self, parent, text, command, bg=PANEL, fg=TEXT, font=None):
        btn = self._nav_button(parent, text, command)
        btn.base_bg = bg
        btn.configure(bg=bg, fg=fg, font=font or self.fonts["nav"],
                      pady=self.tap_pady, padx=self.pad + 6)
        return btn

    def _build_guide(self, part, page):
        frame = tk.Frame(self.container, bg=BG)
        start = lambda: self.show_home(send=True)          # noqa: E731

        # Top bar: guide name (left), Start the exhibit (right).
        top = tk.Frame(frame, bg=BG)
        top.pack(fill="x", padx=self.pad, pady=(self.pad, 0))
        start_btn = self._guide_button(top, "Start the exhibit  ›", start,
                                       bg=GUIDE_ACCENT, fg=GUIDE_DARK)
        start_btn.pack(side="right")
        if part is not None:
            self._guide_button(top, "☰  Contents", lambda: self.show_guide()).pack(side="left")
        tk.Label(top, text="Staff guide", font=self.fonts["nav"], fg=GUIDE_ACCENT, bg=BG).pack(
            side="left", padx=self.pad)

        if part is None:
            return self._guide_contents(frame)

        sec = GUIDE[part]
        pages = sec["pages"]
        color = GUIDE_ACCENT
        tk.Frame(frame, bg=color, height=5).pack(fill="x", padx=self.pad, pady=(self.pad // 2, 0))

        bar = tk.Frame(frame, bg=BG)
        bar.pack(side="bottom", fill="x", padx=self.pad, pady=self.pad)
        bar.columnconfigure(1, weight=1)
        prev_btn = self._nav_button(bar, self.ui("prev"), None)
        next_btn = self._nav_button(bar, self.ui("next"), None)
        for b in (prev_btn, next_btn):
            b.configure(pady=self.pad + 2)
        where = tk.Label(bar, font=self.fonts["status"], fg=MUTED, bg=BG)
        prev_btn.grid(row=0, column=0, sticky="w")
        where.grid(row=0, column=1)
        next_btn.grid(row=0, column=2, sticky="e")
        next_btn.base_bg = color
        next_btn.configure(bg=color, fg=GUIDE_DARK)

        heading = self._fixed_heading(frame)
        panel = tk.Frame(frame, bg=PANEL)
        panel.pack(fill="both", expand=True, padx=self.pad)
        panel.columnconfigure(0, weight=1)
        panel.rowconfigure(0, weight=1)
        txt = self._guide_text(panel)
        cv = tk.Canvas(panel, bg=PANEL, highlightthickness=0, bd=0)
        colors = {"fg": TEXT, "muted": MUTED, "go": GUIDE_GO, "stop": GUIDE_STOP, "look": GUIDE_LOOK,
                  "dark": GUIDE_DARK, "panel": PANEL, "font": self.family, "px": GUIDE_PX - 4}

        def draw(_event=None):
            cv.delete("all")
            if frame.diagram and cv.winfo_width() > 50:
                GUIDE_DIAGRAMS[frame.diagram](cv, cv.winfo_width(), cv.winfo_height(), colors)
        cv.bind("<Configure>", draw)

        def check_fit(_event=None):
            """The text has one size; a page that is too long is cut off, so say so in the log."""
            seen = txt.winfo_height()
            if seen > 50 and (txt.count("1.0", "end", "update", "ypixels") or 0) > seen:
                print(f"[controller] guide text does not fit: {sec['title']!r} / {heading.cget('text')!r}",
                      file=sys.stderr)
        txt.bind("<Configure>", check_fit)

        def show_page(i):
            frame.part, frame.page = part, i
            head, body, *diagram = pages[i]
            frame.diagram = diagram[0] if diagram else None
            for px in range(-self.fonts["head"].cget("size"), 17, -1):
                if self._font(px, True).measure(head) <= self.width - 2 * self.pad:
                    break
            heading.configure(text=head, font=self._font(px, True))
            self._guide_fill(txt, body)
            # The drawing takes the right 44% of the panel; without one the text has it all.
            if frame.diagram:
                panel.columnconfigure(1, weight=0, minsize=int(self.width * 0.44))
                cv.grid(row=0, column=1, sticky="nsew", padx=(0, self.pad), pady=self.pad)
                draw()
            else:
                panel.columnconfigure(1, weight=0, minsize=0)
                cv.grid_remove()
            self.root.after_idle(check_fit)
            where.configure(text=f"Part {part + 1} of {len(GUIDE)}  ·  {sec['title']}\n"
                                 + "  ".join("●" if k == i else "○" for k in range(len(pages))))
            if i > 0:
                prev_btn.command = lambda: show_page(i - 1)
            elif part > 0:
                prev_btn.command = lambda: self.show_guide(part - 1, len(GUIDE[part - 1]["pages"]) - 1)
            else:
                prev_btn.command = lambda: self.show_guide()
            if i < len(pages) - 1:
                next_btn.command, label = (lambda: show_page(i + 1)), "Next  ›"
            elif part < len(GUIDE) - 1:
                next_btn.command, label = (lambda: self.show_guide(part + 1)), f"Part {part + 2}  ›"
            else:
                next_btn.command, label = start, "Start  ✓"
            next_btn.configure(text=label)

        frame.diagram = None
        show_page(max(0, min(page, len(pages) - 1)))
        return frame

    def _guide_text(self, parent):
        """Read-only text box for a guide page, with the colour marks of staff_guide.py as tags."""
        body = (self.family, -GUIDE_PX)
        bold = (self.family, -GUIDE_PX, "bold")
        txt = tk.Text(parent, font=body, fg=TEXT, bg=PANEL, wrap="word", bd=0, highlightthickness=0,
                      padx=0, pady=0, cursor="none" if not self.admin else "", takefocus=0,
                      spacing1=3, spacing2=3, spacing3=3)
        txt.grid(row=0, column=0, sticky="nsew", padx=self.pad, pady=self.pad)
        txt.tag_configure("go", background=GUIDE_GO, foreground=GUIDE_DARK, font=bold)
        txt.tag_configure("stop", background=GUIDE_STOP, foreground=GUIDE_DARK, font=bold)
        txt.tag_configure("look", foreground=GUIDE_LOOK, font=bold)
        return txt

    @staticmethod
    def _guide_fill(txt, text):
        """Puts `text` in the box: [x] green key, [!x] red key, {x} amber words."""
        txt.configure(state="normal")
        txt.delete("1.0", "end")
        pos = 0
        for m in GUIDE_MARK.finditer(text):
            txt.insert("end", text[pos:m.start()])
            if m.group(3) is not None:
                txt.insert("end", m.group(3), "look")
            else:
                # Non-breaking spaces keep a key in one piece and give it a little padding.
                txt.insert("end", "\u00a0" + m.group(2).replace(" ", "\u00a0") + "\u00a0",
                           "stop" if m.group(1) else "go")
            pos = m.end()
        txt.insert("end", text[pos:])
        txt.configure(state="disabled")

    def _guide_contents(self, frame):
        """First page of the guide: the colour code and the four parts as big buttons."""
        frame.part, frame.page = None, 0
        tk.Label(frame, text="Four parts. Tap one to read it.",
                 font=self.fonts["head"], fg=TEXT, bg=BG, anchor="w", justify="left",
                 wraplength=self.width - 2 * self.pad).pack(fill="x", padx=self.pad,
                                                             pady=(self.pad, 0))
        legend = tk.Frame(frame, bg=BG)
        legend.pack(fill="x", padx=self.pad, pady=(self.pad // 2, self.pad // 2))
        if GUIDE_TIMEOUT_S:
            tk.Label(legend, text=f"Starts by itself after {GUIDE_TIMEOUT_S // 60} min", font=self.fonts["status"],
                     fg=MUTED, bg=BG).pack(side="right")
        bold = (self.family, -GUIDE_PX, "bold")
        for chip, bg, fg, meaning in (("3", GUIDE_GO, GUIDE_DARK, "press or tap"),
                                      ("q", GUIDE_STOP, GUIDE_DARK, "never press"),
                                      ("Wait", PANEL, GUIDE_LOOK, "check or wait")):
            tk.Label(legend, text=f" {chip} ", font=bold, bg=bg, fg=fg).pack(side="left")
            tk.Label(legend, text=meaning, font=(self.family, -GUIDE_PX), bg=BG, fg=TEXT).pack(
                side="left", padx=(self.pad // 2, self.pad * 2))
        grid = tk.Frame(frame, bg=BG)
        grid.pack(fill="both", expand=True, padx=self.pad, pady=(0, self.pad))
        cols = 1 if self.portrait else 2
        for c in range(cols):
            grid.columnconfigure(c, weight=1, uniform="g")
        for r in range(-(-len(GUIDE) // cols)):
            grid.rowconfigure(r, weight=1, uniform="g")
        for k, sec in enumerate(GUIDE):
            tile = TouchTile(grid, title=f"{k + 1}.  {sec['title']}",
                             subtitle=f"{len(sec['pages'])} pages",
                             accent=GUIDE_ACCENT,
                             command=lambda k=k: self.show_guide(k), fonts=self.fonts,
                             fit=lambda w, h: (self._font(min(28, max(16, h // 4)), True),
                                               self.fonts["small"], max(1, w - 40)))
            r, c = divmod(k, cols)
            tile.grid(row=r, column=c, sticky="nsew", padx=self.pad // 2, pady=self.pad // 2)
        return frame

    # ---- navigation ----------------------------------------------------------

    def _swap(self, frame):
        for child in self.container.winfo_children():
            child.pack_forget()
        frame.pack(fill="both", expand=True)
        self.active = frame

    def show_home(self, send=True):
        if self.detail is not None:
            self.detail.destroy()
            self.detail = None
        if self.guide is not None:
            self.guide.destroy()
            self.guide = None
        self._swap(self.home)
        self.current_layer = IDLE_LAYER
        if send:
            self.link.set_layer(IDLE_LAYER)

    def show_detail(self, layer):
        if self.detail is not None:
            self.detail.destroy()
        self.detail = self._build_detail(layer)     # its first slide sends the picture
        self._swap(self.detail)

    def quit(self):
        print(f"[controller] closed with Exit/Esc at {time.strftime('%H:%M:%S')}", flush=True)
        self.link.set_layer(IDLE_LAYER)
        self.root.destroy()


def selftest():
    """Draws the staff guide and every slide in both languages beyond the edge of the screen. Run by
    scripts/update_from_github.sh before an update is installed, so an error that only shows when a
    screen is built never reaches the exhibit. Text that does not fit is printed, not an error."""
    try:
        root = tk.Tk()
    except tk.TclError as e:
        print(f"selftest skipped: {e}")
        return 0
    errors = []
    root.report_callback_exception = lambda *exc: errors.append("".join(traceback.format_exception(*exc)))
    root.overrideredirect(True)
    # Not 127.0.0.1, so the app takes the mapper as running; nothing listens there.
    app = ControllerApp(root, MapperLink("127.0.0.2", 9), (800, 480, -4000, -4000), force_admin=False)
    while app.loading is not None and not errors:
        root.update()
        time.sleep(0.01)
    for part, sec in enumerate(GUIDE):
        for page in range(len(sec["pages"])):
            app.show_guide(part, page)
            root.update()
    for lang in LANGS:
        app.show_home()
        app._set_lang(lang)
        root.update()
        for layer in LAYERS:
            for page in range(len(layer["slides"]) + 1):       # + 1: Sources
                app.show_home()
                app.detail = app._build_detail(layer, page)
                app._swap(app.detail)
                root.update()
    print("".join(errors) or "controller ok: every screen drawn")
    return 1 if errors else 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--host", default="127.0.0.1",
                   help="host running NederlandMapper (default 127.0.0.1)")
    p.add_argument("--port", type=int, default=9000, help="OSC port (default 9000)")
    p.add_argument("--geometry", type=parse_geometry,
                   help="force window placement, e.g. 800x480+0+0")
    p.add_argument("--windowed", action="store_true",
                   help="800x480 decorated window for testing on a desktop")
    p.add_argument("--show-cursor", action="store_true",
                   help="always show the pointer and Exit button (by default they "
                        "appear only while a mouse and keyboard are plugged in)")
    p.add_argument("--selftest", action="store_true",
                   help="draw every screen out of sight and exit (1 = an error)")
    args = p.parse_args(argv)
    if args.selftest:
        sys.exit(selftest())

    root = tk.Tk()

    def log_tk_error(exc, val, tb):
        print("[controller] error in UI callback:", file=sys.stderr)
        traceback.print_exception(exc, val, tb, file=sys.stderr)
        sys.stderr.flush()
    root.report_callback_exception = log_tk_error

    if args.windowed:
        geometry = args.geometry or (800, 480, 50, 50)
    else:
        geometry = args.geometry or find_dsi_geometry()
        if geometry is None:
            # Fall back to the whole (primary) screen.
            geometry = (root.winfo_screenwidth(), root.winfo_screenheight(), 0, 0)
            print("[controller] DSI output not found via xrandr; using full screen",
                  file=sys.stderr)
        # Borderless, always on top, exactly covering the touchscreen.
        root.overrideredirect(True)
        root.attributes("-topmost", True)

    link = MapperLink(args.host, args.port)
    ControllerApp(root, link, geometry, force_admin=args.show_cursor)
    print(f"[controller] sending OSC to {args.host}:{args.port}; window {geometry}")
    root.mainloop()


if __name__ == "__main__":
    main()

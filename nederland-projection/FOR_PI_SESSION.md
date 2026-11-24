# For the Pi session: glacier timeline (cloud session, 2026-11-23)

The user asked for "animation features for the glacier projection, to see how the glaciers have shrunk over time, with
pages on the touchscreen showing it". Everything except the two files that only exist on the Pi is done and tested here.
Your part is about 30 lines in `nederland_control.py`, four entries in `LayerSource.cpp`, and copying files.

## What is in this package

| File | Goes to | What it is |
|---|---|---|
| `controller/glacier_record.py` | `~/nederland-projection/controller/` | new: Arapaho's measured areas 1900, 1960, 1973, 1999 and their sources (no dependencies) |
| `controller/glacier_timeline.py` | `~/nederland-projection/controller/` | new: Tkinter widget, the animated timeline (Tk only, no PIL) |
| `controller/exhibit_content.py` | `~/nederland-projection/controller/` | changed: four new Water slides after "Five small glaciers", new `"timeline"` slide field, Water sources updated. Nothing else changed (diff against yours first) |
| `scripts/make_glacier_timeline.py` | `~/nederland-projection/scripts/` | new: draws views 24-27 (PIL); run on the Pi or use the PNGs below |
| `layer-images/24 Glacier - 1900/` ... `27 Glacier - 1999/` | `~/Desktop/Nederland Layer Images/` | the four pictures, already made |
| `SOURCES.md`, `MAP_SPEC.md` | `~/nederland-projection/` | five new rows under Water & Glaciers; new views 24-27 and a "Glacier timeline" section |
| `preview/` | nowhere | screenshots and a GIF for the user |

## 1. Mapper: views 24 to 27

`LayerSource.cpp`: add four entries to the `layers` vector after 23, same pattern as the others, names
"Glacier 1900", "Glacier 1960", "Glacier 1973", "Glacier 1999" (ids 24, 25, 26, 27). `/layer` must accept 0-27
(the range check follows the vector size, if it does not, widen it). Rebuild app-only (`make JOBS=-j3`, keep
`std_compat.h`'s mtime, sync with `rsync -a --checksum`). Copy the four folders into the Desktop folder; `STATUS.txt`
should list views 24-27 OK.

No mapper change is needed for the animation itself: the widget sends `/layer` at each measured year and the existing
cross-dissolve (0.8 s) does the blending. Leave `/fade` alone.

## 2. Controller: show the widget on slides with `"timeline"`

In `_build_detail`, where a slide's key strip is drawn (`_draw_key`), do this instead when
`slide.get("timeline") == "arapaho"`:

```python
from glacier_timeline import GlacierTimeline   # at the top of the file

# in _build_detail, for the slide being shown:
if slide.get("timeline") == "arapaho":
    self.timeline = GlacierTimeline(
        key_area,                          # the frame the key strip would use
        lang=self.lang,
        on_view=self._timeline_view,       # see below
        start_year=getattr(self, "timeline_year", None),
        theme={"bg": PANEL_BG, "fg": TEXT_FG, "muted": MUTED_FG,
               "accent": layer["color"], "font": FONT_FAMILY},   # your real names
    )
    self.timeline.pack(fill="both", expand=True)
else:
    self.timeline = None
    ... draw the key as now ...
```

```python
def _timeline_view(self, view):
    # Same rule as slides: only send when the view changes, and remember it so the
    # link watch re-sends it after a mapper restart.
    if view != self.current_layer:
        self.current_layer = view
        self.send_layer(view)              # your existing OSC send
```

Keep the place across a language change: before the detail page is rebuilt for the other language,
`self.timeline_year = self.timeline.year() if self.timeline else None`. Clear `self.timeline_year = None` when the
visitor goes to another slide, Home, or the idle reset, so the timeline starts at 1900 next time.

Leaving the slide (Back, Next, Home, idle reset, language rebuild) destroys the widget, and its `<Destroy>` handler
cancels its timer: nothing else to stop. The next slide sends its own `view` (27), as slides already do.

Space: the widget needs about 150 px height and 700 px width; it was tested at 780 x 199 and 720 x 150 (EN and ES).
The slide text is 29 words (EN) and 26 (ES), so it should stay at 30 px with room left for the widget. If the fit
code shrinks the text, give the widget a fixed height of 160 instead of `expand=True`.

The idle reset: the widget does not count as a touch and does not keep the screen awake. A visitor who walks away
mid-animation gets the normal reset after `IDLE_RESET_S`.

## 3. Check

- `harness/tour2.py` (or its successor): all Water slides EN + ES, the new ones included, fit at 30 px.
- On the timeline slide: plays by itself, `/layer` 24, 25, 26, 27 in that order, holds 3.5 s on 1999, back to 24;
  tap 1960 = pauses on 1960 and sends 25; Play continues; Español keeps the year; Next sends 27 and the timer stops
  (no more `/layer` from the widget in the log).
- Scrot of HDMI-1 on views 24 and 27: a small round white disc at the Arapaho cirque, a ring around it on 27.
- Then `stop_all.sh`, update CLAUDE.md, FOR_CLOUD_SESSION.md, backup to the stick.

## Things the user should know (also told them in the chat)

- Only Arapaho has a measured area series in the sources used, so only Arapaho animates. The other four glaciers keep
  their view-11 dots on the "Five small glaciers" slide.
- The disc is the true area at the model's scale but not the glacier's shape (no outlines for those years are on hand).
  On an 18 in model it shrinks from about 12.5 mm to 8.6 mm across. That is small: the touchscreen shows the same two
  shapes large.
- Nothing is interpolated: between 1900 and 1960 the model keeps showing 1900 until the play head reaches 1960.
- Spanish of the four new slides is a translation by the cloud session and needs the native-speaker read like the rest.

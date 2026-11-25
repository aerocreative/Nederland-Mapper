# For the Pi session: merge through GitHub, then add the glacier timeline (cloud session, 2026-11-23/24)

Start with section 0. It replaces the USB stick as the way files move between the Pi and the cloud session.

## 0. Merge your UI changes with the cloud changes through GitHub (2026-11-24)

The user's plan: the Pi's UI changes and the cloud session's changes meet in the private repo
`aerocreative/Nederland-Mapper`, and you merge them. Facts about the repo you need:

- Commit `d77f7dd` is the Pi exactly as of the 2026-11-11 23:39 backup (V2 plus the three changes of hand-off entry 9).
  Everything on `main` after it came from the cloud session: the glacier timeline (PR #1) and a wording pass
  (`cloud/merge-guide`). Use `d77f7dd` as the base for your side so git sees two sets of changes from one starting point.
- The repo only holds part of the project. It has no `nederland_control.py`, no `NederlandMapper/` sources, and only
  one of the scripts. Your UI changes in those files cannot conflict with anything; they arrive as new files.
- Paths in the repo: `nederland-projection/...` mirrors `~/nederland-projection/...`, except the map spec, which is
  `nederland-map-spec.md` at the repo root (your `MAP_SPEC.md`), and your `CLAUDE.md`, which is
  `nederland-projection/CLAUDE.md`. The release READMEs are in `releases/`, the p5 sketch in `p5/Code.txt`.

Steps:

1. Access. The repo is private. The user signs in (`gh auth login`, or an SSH key added to their GitHub account);
   you cannot type the password. Then `git clone https://github.com/aerocreative/Nederland-Mapper ~/nederland-mapper`.
2. Branch from the shared base: `git -C ~/nederland-mapper switch -c pi-ui d77f7dd`.
3. Copy your current files into the clone (`rsync -a`), mapped as above. Add the rest of the project as new files:
   `controller/`, `NederlandMapper/` (sources, `addons.make`, `config.make`, `Makefile`, `bin/data/*.default.xml`;
   not the binary, `obj/`, `mapping_backups/` or logs), `scripts/`, `system/`, `autostart/`, `icons/`, `README.md`,
   `VERSION`, the addon patch diff. Leave out `logs/`, `update-backups/`, `map-data/` (cached OSM data, refetchable),
   pictures, zips, `__pycache__`, and anything with a key. Before committing, run
   `git diff --cached | grep -niE "apikey|api_key|token|password|secret"` and show the user any hit.
4. Commit on `pi-ui` ("Pi state <date>: UI changes ..."), then `git merge origin/main`.
5. Conflicts, if any, resolve like this:
   - `controller/exhibit_content.py`: keep your UI fields and layout changes and also keep the cloud side's four new
     Water slides, the `"timeline"` field and the updated Water sources. Visitor wording follows the user's rules at the
     top of the file; every fact must still be in `SOURCES.md`.
   - `nederland-map-spec.md`: the cloud side wins for the footprint, formula, layer sources and the glacier section;
     your side wins for "Pi software state", calibration and Pi open items.
   - `CLAUDE.md`, `HOW_IT_WORKS.md`, `FOR_CLOUD_SESSION.md`: yours win (they are your record); then apply section 4.
   - `SOURCES.md`: keep both sides' rows.
6. Do sections 1 to 3 below on the merged code. If your new UI no longer has `_build_detail` / `_draw_key`, the code
   in section 2 is a sketch: what must hold is that a slide with `"timeline": "arapaho"` shows `GlacierTimeline` where
   its key would go, sends `/layer` only when the view changes, keeps the year across a language switch and starts
   at 1900 after any other navigation.
7. Copy the merged tree back to the running project with `rsync -a --checksum` (never plain `rsync -a` or `cp`
   into the oF app folder: a new mtime on `std_compat.h` forces a full rebuild). Rebuild, test, `stop_all.sh`.
8. Push `pi-ui`, open a PR into `main` and merge it, then pull `main` (the user's rule: "push" means the change ends
   up merged into `main`, not left on a branch). Update the "Not in this repo yet" list in `README.md` in the same PR.

From then on the repo is the hand-off: commit there instead of writing loose files to the stick, and record what
changed in `FOR_CLOUD_SESSION.md` as before.

## Files in the glacier package

| File | Goes to | Contents |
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
(the range check follows the vector size; if it does not, widen it). Rebuild app-only (`make JOBS=-j3`, keep
`std_compat.h`'s mtime, sync with `rsync -a --checksum`). Copy the four folders into the Desktop folder; `STATUS.txt`
should list views 24-27 OK.

The animation itself needs no mapper change: the widget sends `/layer` at each measured year and the existing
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
cancels its timer, so nothing else needs stopping. The next slide sends its own `view` (27), as slides already do.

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

## 4. Wording pass on the Pi's own docs (user request, 2026-11-24)

The user asked for a pass over all project text to remove AI-sounding writing. The cloud session edited the files it
owns (MAP_SPEC.md, this file, the glacier scripts). The copies of your files in the project are mirrors that your next
backup overwrites, so make these changes on the Pi. Facts stay as they are; only wording changes.

- Everywhere in `CLAUDE.md` and `HOW_IT_WORKS.md`: no em dashes (—). Replace each with a period, comma, colon or
  parentheses, whichever fits the sentence. Leave dashes inside code, commands and paths alone.
- `HOW_IT_WORKS.md`:
  - Title: `# Nederland Topographic Projection: how it works`.
  - "The projector notices new pictures **within a few seconds** — no restart." -> "The projector notices new
    pictures **within a few seconds**, with no restart."
  - "Run `~/nederland-projection/scripts/status.sh` in a terminal — it shows" -> "... in a terminal. It shows".
  - Restore step 5: "(... to rebuild: `make JOBS=-j3` there — it takes a long time the first time)" -> "(... to
    rebuild: `make JOBS=-j3` there; the first build takes a long time)".
  - Daily use, Exit bullet: delete the repeated "(Exit needs a mouse **and** keyboard plugged in.)"; the bullet
    already says so.
- `CLAUDE.md`: title `# Nederland Topographic Projection: project context`; session headings like "Session 2026-11-02
  — live temperature ..." become "Session 2026-11-02: live temperature ...".
- The visitor text in `exhibit_content.py` was checked and needs no change; it already follows the user's rules.

## Things the user should know (also told them in the chat)

- Only Arapaho has a measured area series in the sources used, so only Arapaho animates. The other four glaciers keep
  their view-11 dots on the "Five small glaciers" slide.
- The disc is the true area at the model's scale but not the glacier's shape (no outlines for those years are on hand).
  On an 18 in model it shrinks from about 12.5 mm to 8.6 mm across. That is small, so the touchscreen shows the same
  two shapes large.
- Nothing is interpolated: between 1900 and 1960 the model keeps showing 1900 until the play head reaches 1960.
- Spanish of the four new slides is a translation by the cloud session and needs the native-speaker read like the rest.

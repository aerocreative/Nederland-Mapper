#!/bin/bash
# Installs whatever is new on GitHub (aerocreative/Nederland-Mapper, branch main).
# Run every 5 minutes by the user timer nederland-update.timer; safe to run by hand.
# start_all.sh runs it with --at-start: at most 10 s to reach GitHub, and a change that
# needs the mapper built (minutes) is left to the timer so the exhibit starts at once.
#   1. fetch; stop if main has not moved and nothing is waiting
#   2. pull into ~/nederland-mapper (fast-forward only, never reset)
#   3. check the Python files; build the mapper if its sources changed
#   4. copy into place. Anything replaced or removed is kept in ~/backups/github-update/
#   5. restart the exhibit if it is running, only while it shows the home screen
# A failed check or build leaves the running exhibit as it was.
# Never touches: the saved mapping, API keys, logs, anything needing root (system/).
# Always the installed copy, even when this file is run from the clone.
[ "$(cd "$(dirname "$0")/.." && pwd)" = "$HOME/nederland-projection" ] || exec "$HOME/nederland-projection/scripts/update_from_github.sh" "$@"
. "$(dirname "$0")/common.sh"
CLONE="$HOME/nederland-mapper"
AT_START=; FETCH_S=60
[ "$1" = --at-start ] && { AT_START=1; FETCH_S=10; }
export GIT_TERMINAL_PROMPT=0
STATE="$HOME/.config/nederland/deployed_commit"
BTN_DIR="$HOME/Desktop/Nederland Button Pictures"
BAK="$HOME/backups/github-update/$(date +%Y%m%d-%H%M%S)"
PENDING="$RUN_DIR/update_restart_pending"
BAD="$RUN_DIR/update_failed_commit"
exec 9> "$RUN_DIR/update.lock"; flock -n 9 || exit 0

# say TEXT: log it; `once` keeps a repeating message to one line until it changes.
say() { echo "$*"; log_event "update: $*"; }
once() { [ "$(cat "$RUN_DIR/update.last" 2>/dev/null)" = "$*" ] || say "$*"; printf %s "$*" > "$RUN_DIR/update.last"; }

# Restart only if the exhibit runs and shows the home screen (heartbeat: "frame fps layer").
restart_if_idle() {
  [ -e "$PENDING" ] || return 0
  if ! supervisor_pid controller > /dev/null; then rm -f "$PENDING"; return 0; fi
  if [ "$(awk '{print $3; exit}' "$HEARTBEAT_FILE" 2>/dev/null)" != 0 ]; then
    once "restart waiting: exhibit in use"; return 0
  fi
  rm -f "$PENDING"; say "restarting the exhibit"
  NEDERLAND_NO_GUIDE=1 DISPLAY="${DISPLAY:-:0}" "$PROJECT_DIR/scripts/restart_all.sh" 9>&-
}

cd "$CLONE" || exit 1
timeout $FETCH_S git fetch -q origin main 2>/dev/null || { once "cannot reach GitHub"; restart_if_idle; exit 0; }
new="$(git rev-parse origin/main)"; old="$(cat "$STATE" 2>/dev/null)"
if [ "$new" = "$old" ]; then restart_if_idle; exit 0; fi
[ "$(cat "$BAD" 2>/dev/null)" = "$new" ] && { restart_if_idle; exit 0; }   # already failed; wait for a fix

if [ "$(git branch --show-current)" != main ] || [ -n "$(git status --porcelain)" ]; then
  once "waiting: $CLONE has unfinished work (branch $(git branch --show-current))"; restart_if_idle; exit 0
fi
git merge -q --ff-only origin/main || { once "main cannot fast-forward; needs a person"; exit 1; }
SRC="$CLONE/nederland-projection"
fail() { echo "$new" > "$BAD"; say "FAILED at ${new:0:7}: $*; keeping the version that runs"; exit 1; }

# Checks before anything is installed.
for f in "$SRC"/controller/*.py "$SRC"/scripts/*.py; do
  python3 -I -c 'import sys; compile(open(sys.argv[1]).read(), sys.argv[1], "exec")' "$f" 2>/dev/null || fail "Python error in $(basename "$f")"
done
python3 -I "$SRC/controller/exhibit_content.py" > /dev/null 2>&1 || fail "slide text check (run controller/exhibit_content.py to see why)"
# Draw every touchscreen screen out of sight. Only exit code 1 is an error: with no display yet it is skipped.
DISPLAY="${DISPLAY:-:0}" timeout 120 python3 -B "$SRC/controller/nederland_control.py" --selftest > /tmp/nederland_selftest.log 2>&1
[ $? = 1 ] && fail "touchscreen check (see /tmp/nederland_selftest.log)"
for f in "$SRC"/scripts/*.sh; do bash -n "$f" 2>/dev/null || fail "shell error in $(basename "$f")"; done
[ -s "$SRC/scripts/start_all.sh" ] || fail "start_all.sh missing"

# Mapper: build first (--checksum keeps std_compat.h's time, see NOTES.md).
APP="$SRC/NederlandMapper"
if [ -n "$(rsync -rcn --out-format=%n "$APP/src/" "$OF_APP_DIR/src/")" ] \
   || ! cmp -s "$APP/addons.make" "$OF_APP_DIR/addons.make" || ! cmp -s "$APP/config.make" "$OF_APP_DIR/config.make"; then
  [ -n "$AT_START" ] && { once "mapper build needed for ${new:0:7}: starting the installed version first"; exit 0; }
  mkdir -p "$BAK"
  say "building the mapper for ${new:0:7}"
  cp -a "$OF_APP_DIR/src" "$OF_APP_DIR/addons.make" "$OF_APP_DIR/config.make" "$OF_APP_DIR/bin/NederlandMapper" "$BAK/"
  rsync -a --checksum "$APP/src/" "$OF_APP_DIR/src/"
  cp "$APP/addons.make" "$APP/config.make" "$OF_APP_DIR/"
  if ! (cd "$OF_APP_DIR" && make JOBS=-j3 > /tmp/nederland_build.log 2>&1); then
    rsync -a --checksum "$BAK/src/" "$OF_APP_DIR/src/"; cp "$BAK/addons.make" "$BAK/config.make" "$OF_APP_DIR/"
    cp -a "$BAK/NederlandMapper" "$OF_APP_DIR/bin/NederlandMapper.restored" && mv -f "$OF_APP_DIR/bin/NederlandMapper.restored" "$OF_APP_DIR/bin/NederlandMapper"
    fail "mapper build (see /tmp/nederland_build.log)"
  fi
fi

mkdir -p "$BAK"
# Install. Replaced files go to $BAK; files deleted on GitHub are moved there too.
# From here on a failed copy is not recorded as deployed, so the next run tries again.
put() { rsync -rlpc --backup --backup-dir="$BAK/$2" "${@:4}" "$1" "$3"; }
ok=1
put "$SRC/" project "$PROJECT_DIR/" --exclude NOTES.md --exclude __pycache__ --exclude logs/ || ok=0
put "$CLONE/nederland-map-spec.md" project "$PROJECT_DIR/MAP_SPEC.md" || ok=0
put "$SRC/NOTES.md" home "$HOME/NOTES.md" || ok=0
[ -d "$CLONE/layer-images" ] && { put "$CLONE/layer-images/" layer-images "$IMAGES_DIR/" || ok=0; }
[ -d "$CLONE/button-pictures" ] && { put "$CLONE/button-pictures/" button-pictures "$BTN_DIR/" || ok=0; }
# Slide animations: the data pictures the mapper draws them from on the GPU (anim*.png, anim.txt) and the
# videos it falls back to; frames and the generator stay in the clone. The mapper reads them from here.
[ -d "$CLONE/animations" ] && { put "$CLONE/animations/" animations "$PROJECT_DIR/animations/" --include='*/' --include='loop.mp4' --include='anim*.png' --include='anim.txt' --exclude='*' || ok=0; }
# Slide sounds (V4): only the .ogg files; the generator and credits stay in the clone.
[ -d "$CLONE/audio" ] && { put "$CLONE/audio/" audio "$PROJECT_DIR/audio/" --include='*.ogg' --exclude='*' || ok=0; }
if [ -n "$old" ] && git cat-file -e "$old" 2>/dev/null; then
  while IFS= read -r -d '' f; do
    case "$f" in
      nederland-projection/NOTES.md) continue ;;
      nederland-projection/*) t="$PROJECT_DIR/${f#nederland-projection/}" ;;
      layer-images/*) t="$IMAGES_DIR/${f#layer-images/}" ;;
      button-pictures/*) t="$BTN_DIR/${f#button-pictures/}" ;;
      audio/*.ogg) t="$PROJECT_DIR/$f" ;;
      *) continue ;;
    esac
    [ -f "$t" ] && mkdir -p "$BAK/removed/$(dirname "$f")" && mv "$t" "$BAK/removed/$f"
  done < <(git diff -z --no-renames --name-only --diff-filter=D "$old" "$new")
fi
[ "$ok" = 1 ] || { say "copying failed at ${new:0:7}; will try again"; exit 1; }
find "$BAK" -type d -empty -delete 2>/dev/null
mkdir -p "$(dirname "$STATE")"; echo "$new" > "$STATE"; rm -f "$BAD"
say "installed ${new:0:7} ($(git log -1 --format=%s "$new"))"
touch "$PENDING"
restart_if_idle

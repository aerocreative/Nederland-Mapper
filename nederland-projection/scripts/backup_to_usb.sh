#!/bin/bash
# Back up the whole project to every USB stick mounted under /media/$USER:
#   NederlandProjection_<date>_<time>.zip   everything needed to rebuild, incl. the pictures
#   CLAUDE.md, HOW_IT_WORKS.md              loose, always the latest copy
#   FOR_CLOUD_SESSION.md, SOURCES.md, MAP_SPEC.md   loose too: the hand-off to the cloud chat session
# Older zips on the stick are never deleted.
#
# Usage: backup_to_usb.sh [/media/map/SOME_STICK ...]
#   NEDERLAND_BACKUP_NAME=NederlandProjection_V1 backup_to_usb.sh [folder ...]   a named release zip
#   (any writable folder works as a target, not only a stick)
. "$(dirname "$0")/common.sh"

targets=("$@")
if [ ${#targets[@]} -eq 0 ]; then
  for m in /media/"$USER"/*; do
    if [ -d "$m" ] && mountpoint -q "$m" && [ -w "$m" ]; then targets+=("$m"); fi
  done
fi
if [ ${#targets[@]} -eq 0 ]; then
  echo "No writable USB stick found under /media/$USER. Plug one in and try again."
  exit 1
fi

STAMP="$(date +%Y-%m-%d_%H%M)"
NAME="${NEDERLAND_BACKUP_NAME:-NederlandProjection_$STAMP}"
STAGE="$(mktemp -d /tmp/nederland-backup.XXXXXX)"
trap 'rm -rf "$STAGE"' EXIT
ROOT="$STAGE/$NAME"
mkdir -p "$ROOT"/{system-config/{autostart,desktop,libfm,boot,systemd},addon-patches/ofxPiMapper/src/Types,layer-images,mapper-as-built}

# Notes and guide.
cp "$HOME/CLAUDE.md" "$ROOT/CLAUDE.md"
cp "$PROJECT_DIR/HOW_IT_WORKS.md" "$ROOT/HOW_IT_WORKS.md" 2>/dev/null
LOOSE="CLAUDE.md HOW_IT_WORKS.md FOR_CLOUD_SESSION.md SOURCES.md MAP_SPEC.md"
for f in FOR_CLOUD_SESSION.md SOURCES.md MAP_SPEC.md; do cp "$PROJECT_DIR/$f" "$ROOT/$f" 2>/dev/null; done

# The project (scripts, controller, mapper sources, icon, tuning script, event log).
rsync -a --exclude '__pycache__' --exclude 'obj' "$PROJECT_DIR/" "$ROOT/nederland-projection/"

# The mapper as built: sources, binary, saved mapping and its snapshots (not obj/).
rsync -a --exclude 'obj' "$OF_APP_DIR/" "$ROOT/mapper-as-built/NederlandMapper/"

# The user's pictures and their status file.
if [ -d "$IMAGES_DIR" ]; then
  rsync -a "$IMAGES_DIR/" "$ROOT/layer-images/$(basename "$IMAGES_DIR")/"
fi

# System configuration that lives outside the project.
cp -a "$HOME"/.config/autostart/*.desktop "$ROOT/system-config/autostart/" 2>/dev/null
cp -a "$HOME"/Desktop/*.desktop "$ROOT/system-config/desktop/" 2>/dev/null
cp -a "$HOME/.config/libfm/libfm.conf" "$ROOT/system-config/libfm/" 2>/dev/null
cp -a "$HOME/.xsessionrc" "$ROOT/system-config/xsessionrc" 2>/dev/null
cp -a /boot/firmware/cmdline.txt /boot/firmware/config.txt "$ROOT/system-config/boot/" 2>/dev/null
for f in /etc/systemd/system/nederland-governor.service /etc/systemd/system.conf.d/nederland-watchdog.conf \
         /etc/NetworkManager/conf.d/99-nederland-wifi-powersave.conf /var/log/nederland-tuning.log; do
  [ -r "$f" ] && cp -a "$f" "$ROOT/system-config/systemd/" 2>/dev/null
done

# Addon patches (the addon itself is re-cloned when rebuilding).
ADDON="$HOME/openFrameworks/addons/ofxPiMapper"
if [ -d "$ADDON/.git" ]; then
  git -C "$ADDON" diff > "$ROOT/addon-patches/ofxPiMapper.diff"
  git -C "$ADDON" rev-parse HEAD > "$ROOT/addon-patches/ofxPiMapper-commit.txt"
  for f in Vec2.cpp Vec3.cpp; do cp "$ADDON/src/Types/$f" "$ROOT/addon-patches/ofxPiMapper/src/Types/"; done
fi

rc=0
for usb in "${targets[@]}"; do
  tmp="$usb/.$NAME.zip.partial"
  rm -f "$tmp"
  if ! (cd "$STAGE" && zip -qr "$tmp" "$NAME") ; then echo "zip failed for $usb"; rm -f "$tmp"; rc=1; continue; fi
  if ! unzip -tq "$tmp" >/dev/null 2>&1; then echo "zip check failed for $usb"; rm -f "$tmp"; rc=1; continue; fi
  mv -f "$tmp" "$usb/$NAME.zip"
  for f in $LOOSE; do
    [ -f "$ROOT/$f" ] && cp -f "$ROOT/$f" "$usb/.$f.partial" && mv -f "$usb/.$f.partial" "$usb/$f"
  done
  sync
  echo "Backed up to: $usb"
  echo "   $NAME.zip  ($(du -h "$usb/$NAME.zip" | cut -f1))  + $LOOSE"
done
log_event "backup_to_usb: $NAME -> ${targets[*]} (rc=$rc)"
exit $rc

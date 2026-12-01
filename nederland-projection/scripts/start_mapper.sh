#!/bin/bash
# Run NederlandMapper (ofxPiMapper) full-screen on the projector output.
# Normally started by supervise.sh (see start_all.sh); also fine to run by hand.
#
# Environment (all optional):
#   PROJECTOR_OUTPUT   name of the projector's output (default HDMI-1). The
#                      mapper finds the monitor by this name.
#   PROJECTOR_MONITOR  monitor index to fall back on (default 1).
#   NEDERLAND_OSC_HOST address OSC listens on (default 127.0.0.1 = this Pi only;
#                      0.0.0.0 accepts commands from the network).
#   NEDERLAND_IMAGES_DIR  image folder (default ~/Desktop/Nederland Layer Images).
#   NEDERLAND_ANIMATIONS_DIR  slide animations, <view>_<name>/loop.mp4
#                      (default ~/nederland-projection/animations, installed by the updater).
#   NEDERLAND_AUDIO_DIR  slide sounds, <view>_<name>.ogg
#                      (default ~/nederland-projection/audio, installed by the updater).
. "$(dirname "$0")/common.sh"

PROJECTOR_OUTPUT="${PROJECTOR_OUTPUT:-HDMI-1}"
PROJECTOR_MONITOR="${PROJECTOR_MONITOR:-1}"
export DISPLAY="${DISPLAY:-:0}"
export NEDERLAND_HEARTBEAT="$HEARTBEAT_FILE"
export NEDERLAND_IMAGES_DIR="$IMAGES_DIR"
export NEDERLAND_ANIMATIONS_DIR="${NEDERLAND_ANIMATIONS_DIR:-$PROJECT_DIR/animations}"

cd "$OF_APP_DIR/bin" || { echo "NederlandMapper not built at $OF_APP_DIR"; exit 1; }

# Never run two copies (they would fight over the projector and the OSC port).
# If a stray copy was started by hand, wait for it to end instead.
if pgrep -x NederlandMapper >/dev/null; then
  echo "another NederlandMapper is already running; waiting for it to end"
  while pgrep -x NederlandMapper >/dev/null; do sleep 2; done
fi

exec ./NederlandMapper -f -M "$PROJECTOR_OUTPUT" -m "$PROJECTOR_MONITOR"

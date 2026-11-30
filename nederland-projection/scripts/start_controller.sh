#!/bin/bash
# Launch the touchscreen controller on the DSI display.
# Normally started by supervise.sh (see start_all.sh); also fine to run by hand.
. "$(dirname "$0")/common.sh"

CONTROLLER_DIR="${CONTROLLER_DIR:-$PROJECT_DIR/controller}"
DSI_OUTPUT="${DSI_OUTPUT:-DSI-1}"
export DISPLAY="${DISPLAY:-:0}"

# Make touches land on the DSI panel, not stretched across the whole desktop.
# (Safe to run every time; does nothing if no touch device is found.)
if command -v xinput >/dev/null; then
  xinput list --name-only | grep -iE "touch|ft5x06|goodix|edt" | while read -r dev; do
    xinput map-to-output "$dev" "$DSI_OUTPUT" 2>/dev/null && echo "mapped '$dev' -> $DSI_OUTPUT"
  done
fi

# Stop the screen from blanking during an exhibit.
xset s off -dpms s noblank 2>/dev/null

exec python3 -u "$CONTROLLER_DIR/nederland_control.py" "$@"

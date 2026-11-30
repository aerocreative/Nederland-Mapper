#!/bin/bash
# Start the projection: the mapper (projector) and the touchscreen menu.
# Safe to run any time (boot autostart, desktop icon): whatever is already
# running is left alone. Each program is run under supervise.sh, which restarts
# it if it crashes or hangs.
DIR="$(cd "$(dirname "$0")" && pwd)"
. "$DIR/common.sh"
export DISPLAY="${DISPLAY:-:0}"

# At boot, screen-layout.desktop arranges the screens a couple of seconds after
# login. Wait (up to 30 s) until the projector sits to the right of the
# touchscreen, so the mapper opens on the projector, not the touchscreen.
for _ in $(seq 1 60); do
  xrandr --listmonitors 2>/dev/null | grep -q "HDMI-1.*+800+0" && break
  sleep 0.5
done

# The mapper first; the menu shows a loading screen until the mapper answers.
setsid -f "$DIR/supervise.sh" mapper "$MAPPER_LOG" \
  --heartbeat "$HEARTBEAT_FILE" --hang-after 45 --restart-on-clean-exit \
  -- "$DIR/start_mapper.sh" < /dev/null > /dev/null 2>&1

# Live temperature picture for layer 5 (fetches every 10 min; needs Wi-Fi and
# the API key in ~/.config/nederland/synoptic_key). Independent of the others.
setsid -f "$DIR/supervise.sh" livetemp "$LIVETEMP_LOG" \
  -- python3 -u "$DIR/live_temperature.py" < /dev/null > /dev/null 2>&1

sleep 1

# Closing the menu on purpose (Exit button / Esc) stops everything, mapper included.
# A crash only restarts the menu.
setsid -f "$DIR/supervise.sh" controller "$CONTROLLER_LOG" --stop-all-on-clean-exit \
  -- "$DIR/start_controller.sh" < /dev/null > /dev/null 2>&1

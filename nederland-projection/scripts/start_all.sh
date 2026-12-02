#!/bin/bash
# Start the projection: the mapper (projector) and the touchscreen menu.
# Safe to run any time (boot autostart, desktop icon): whatever is already
# running is left alone. Each program is run under supervise.sh, which restarts
# it if it crashes or hangs.
DIR="$(cd "$(dirname "$0")" && pwd)"
. "$DIR/common.sh"
export DISPLAY="${DISPLAY:-:0}"

# Install what is new on GitHub first (10 s limit to reach it; offline = carry on).
# Skipped when the exhibit already runs, and when the updater itself is restarting it.
# Then start again from the (possibly new) copy of this script.
if [ -z "$NEDERLAND_CHECKED" ] && ! supervisor_pid controller > /dev/null && ! supervisor_pid mapper > /dev/null; then
  NEDERLAND_CHECKED=1 "$DIR/update_from_github.sh" --at-start < /dev/null > /dev/null 2>&1
  NEDERLAND_CHECKED=1 exec "$DIR/start_all.sh"
fi
unset NEDERLAND_CHECKED

# At boot, screen-layout.desktop arranges the screens a couple of seconds after
# login. Wait (up to 30 s) until the projector sits to the right of the
# touchscreen, so the mapper opens on the projector, not the touchscreen.
for _ in $(seq 1 60); do
  xrandr --listmonitors 2>/dev/null | grep -q "HDMI-1.*+800+0" && break
  sleep 0.5
done

# Slide sounds play through the projector's speaker (HDMI0), not the headphone jack.
# Waits up to 10 s for PipeWire to list the HDMI output after login. If the
# projector was not ready when WirePlumber started, the HDMI output never appears
# (only "off" and "pro-audio" profiles); restarting WirePlumber once makes it
# look again (seen after the 2026-12-02 power cycle).
find_hdmi_sink() {
  for _ in $(seq 1 20); do
    hdmi_sink="$(wpctl status 2>/dev/null | sed -n '/Sinks:/,/Sources:/p' | grep -m1 'HDMI' | grep -o '[0-9]\+\.' | head -1 | tr -d .)"
    [ -n "$hdmi_sink" ] && return 0
    sleep 0.5
  done
  return 1
}
if ! find_hdmi_sink; then
  log_event "start_all: no HDMI sound output yet - restarting WirePlumber to look again"
  systemctl --user restart wireplumber 2>/dev/null
  find_hdmi_sink
fi
if [ -n "$hdmi_sink" ] && wpctl set-default "$hdmi_sink" 2>/dev/null; then
  wpctl set-mute "$hdmi_sink" 0 2>/dev/null
  log_event "start_all: sound goes to the projector (HDMI)"
else
  log_event "start_all: no HDMI sound output found - sound stays on the default output"
fi

# The mapper first; the menu shows a loading screen until the mapper answers.
setsid -f "$DIR/supervise.sh" mapper "$MAPPER_LOG" \
  --heartbeat "$HEARTBEAT_FILE" --hang-after 45 --restart-on-clean-exit \
  -- "$DIR/start_mapper.sh" < /dev/null > /dev/null 2>&1

# Live temperature picture for layer 5 (Open-Meteo, every 15 min; needs Wi-Fi).
# Independent of the others.
setsid -f "$DIR/supervise.sh" livetemp "$LIVETEMP_LOG" \
  -- python3 -u "$DIR/live_temperature.py" < /dev/null > /dev/null 2>&1

sleep 1

# Closing the menu on purpose (Exit button / Esc) stops everything, mapper included.
# A crash only restarts the menu.
setsid -f "$DIR/supervise.sh" controller "$CONTROLLER_LOG" --stop-all-on-clean-exit \
  -- "$DIR/start_controller.sh" < /dev/null > /dev/null 2>&1

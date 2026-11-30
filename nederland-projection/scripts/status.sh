#!/bin/bash
# One-screen health report for the projection.
DIR="$(cd "$(dirname "$0")" && pwd)"
. "$DIR/common.sh"
export DISPLAY="${DISPLAY:-:0}"

now=$(date +%s)
line() { printf '%-22s %s\n' "$1" "$2"; }

echo "=== Nederland projection status  $(date '+%F %T') ==="
echo "version                $(head -1 "$PROJECT_DIR/VERSION" 2>/dev/null || echo unmarked)"

for name in mapper controller livetemp; do
  if sp="$(supervisor_pid "$name")"; then
    kids="$(pgrep -P "$sp" | tr '\n' ' ')"
    line "$name" "running (supervisor $sp, program ${kids:-none yet})"
  else
    line "$name" "NOT RUNNING under a supervisor"
  fi
done
pgrep -x NederlandMapper >/dev/null && line "NederlandMapper" "process present" || line "NederlandMapper" "no process"

if [ -f "$HEARTBEAT_FILE" ]; then
  age=$((now - $(stat -c %Y "$HEARTBEAT_FILE")))
  line "mapper heartbeat" "${age}s ago  [frame fps layer: $(cat "$HEARTBEAT_FILE")]"
else
  line "mapper heartbeat" "none yet"
fi
LT="$OF_APP_DIR/bin/data/layers/5_live_temperature.png"
if [ -f "$LT" ]; then
  line "live temperature" "picture $(( (now - $(stat -c %Y "$LT")) / 60 )) min old; last: $(tail -n 1 "$LIVETEMP_LOG" 2>/dev/null)"
else
  line "live temperature" "no picture yet (see $LIVETEMP_LOG)"
fi
if grep -q ":2328 " /proc/net/udp 2>/dev/null; then line "OSC port 9000" "listening"; else line "OSC port 9000" "NOT listening"; fi

echo
echo "--- displays"
xrandr --listmonitors 2>/dev/null | sed 's/^/  /'

echo
echo "--- Pi health"
line "temperature" "$(vcgencmd measure_temp 2>/dev/null | cut -d= -f2)"
th="$(vcgencmd get_throttled 2>/dev/null | cut -d= -f2)"
line "throttled flags" "${th:-?}  (0x0 = all good)"
line "CPU clock" "$(( $(vcgencmd measure_clock arm 2>/dev/null | cut -d= -f2) / 1000000 )) MHz  governor: $(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor 2>/dev/null)"
line "memory" "$(free -m | awk '/Mem:/ {printf "%d MB used, %d MB available of %d MB", $3, $7, $2}')"
line "load / uptime" "$(cut -d' ' -f1-3 /proc/loadavg) / $(uptime -p)"
line "disk /" "$(df -h / | awk 'NR==2 {print $3 " used of " $2 " (" $5 ")"}')"

echo
echo "--- layer images ($IMAGES_DIR)"
if [ -f "$IMAGES_DIR/STATUS.txt" ]; then sed 's/^/  /' "$IMAGES_DIR/STATUS.txt"; else echo "  no STATUS.txt yet (the mapper writes it once it is running)"; fi

echo
echo "--- last events"
tail -n 12 "$EVENT_LOG" 2>/dev/null | sed 's/^/  /' || true

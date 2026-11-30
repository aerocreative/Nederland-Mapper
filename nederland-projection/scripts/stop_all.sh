#!/bin/bash
# Stop the projection for good (the supervisors would otherwise restart it).
# Use restart_all.sh to stop and start again.
DIR="$(cd "$(dirname "$0")" && pwd)"
. "$DIR/common.sh"

# 1. Ask each supervisor to stop; it stops its program first.
for name in controller mapper livetemp; do
  if pid="$(supervisor_pid "$name")"; then
    kill -TERM "$pid" 2>/dev/null
  fi
done

# 2. Wait up to ~12 s for them to finish.
for _ in $(seq 1 24); do
  supervisor_pid mapper >/dev/null || supervisor_pid controller >/dev/null || supervisor_pid livetemp >/dev/null || break
  sleep 0.5
done

# 3. Anything left (programs started by hand, or a stuck supervisor).
pkill -TERM -x NederlandMapper 2>/dev/null
pkill -TERM -f "^python3 (-u )?[^ ]*nederland_control" 2>/dev/null
pkill -TERM -f "^python3 (-u )?[^ ]*live_temperature" 2>/dev/null
sleep 1
pkill -KILL -x NederlandMapper 2>/dev/null
pkill -KILL -f "^python3 (-u )?[^ ]*nederland_control" 2>/dev/null

log_event "stop_all: projection stopped"
echo "stopped"

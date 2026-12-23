#!/bin/bash
# Keeps one program running: restarts it if it crashes, and (optionally) if it
# hangs. Only one supervisor per NAME can run at a time.
#
# Usage:
#   supervise.sh NAME LOGFILE [options] -- COMMAND [ARGS...]
# Options:
#   --heartbeat FILE      restart COMMAND if FILE has not been touched for
#   --hang-after SECONDS    this long (default 45) once it has run that long
#   --restart-on-clean-exit  also restart when COMMAND exits with status 0
#                            (default: a clean exit means "stopped on purpose")
#   --stop-all-on-clean-exit  a clean exit (status 0) stops the WHOLE projection
#                            (runs stop_all.sh): used for the touchscreen app, so
#                            its Exit button / Esc also closes the mapper etc.
#
# Stop it with scripts/stop_all.sh (or kill -TERM the pid in $RUN_DIR/NAME.pid).
# What happens is written to logs/events.log; the program's own output goes to LOGFILE.

. "$(dirname "$0")/common.sh"

name="${1:-}"; logfile="${2:-}"
[ -n "$name" ] && [ -n "$logfile" ] || { echo "usage: $0 NAME LOGFILE [options] -- COMMAND..." >&2; exit 2; }
shift 2

heartbeat=""; hang_after=45; restart_clean=0; stop_all_clean=0; quit_all=0
while [ $# -gt 0 ]; do
  case "$1" in
    --heartbeat) heartbeat="$2"; shift 2 ;;
    --hang-after) hang_after="$2"; shift 2 ;;
    --restart-on-clean-exit) restart_clean=1; shift ;;
    --stop-all-on-clean-exit) stop_all_clean=1; shift ;;
    --) shift; break ;;
    *) break ;;
  esac
done
[ $# -gt 0 ] || { echo "$0: no command given" >&2; exit 2; }

# One supervisor per name. The lock is held on fd 9 for as long as we live;
# the child is started with 9>&- so it never inherits (and keeps) the lock.
exec 9>"$RUN_DIR/$name.lock"
if ! flock -n 9; then
  echo "$name supervisor is already running"
  exit 0
fi
echo $$ > "$RUN_DIR/$name.pid"

stopping=0
child=0
on_stop() {
  stopping=1
  [ "$child" -gt 0 ] && kill -TERM "$child" 2>/dev/null
}
trap on_stop TERM INT HUP
trap 'rm -f "$RUN_DIR/$name.pid"' EXIT

: > "$logfile"
backoff=1
log_event "$name: supervisor started (pid $$)"

while [ "$stopping" = 0 ]; do
  started=$(date +%s)
  [ -n "$heartbeat" ] && rm -f "$heartbeat"
  printf '=== %s starting %s ===\n' "$(date '+%F %T')" "$name" >> "$logfile"
  "$@" >> "$logfile" 2>&1 9>&- &
  child=$!
  log_event "$name: started (pid $child)"

  # Wait for the child; every 2 s look at the heartbeat.
  while kill -0 "$child" 2>/dev/null; do
    sleep 2 &
    wait $!
    [ "$stopping" = 1 ] && break
    if [ -n "$heartbeat" ]; then
      now=$(date +%s)
      if [ $((now - started)) -ge "$hang_after" ]; then
        mtime=$(stat -c %Y "$heartbeat" 2>/dev/null || echo 0)
        age=$((now - mtime))
        if [ "$mtime" -eq 0 ] || [ "$age" -gt "$hang_after" ]; then
          log_event "$name: no sign of life for ${age}s - killing the hung process (pid $child)"
          kill -KILL "$child" 2>/dev/null
        fi
      fi
    fi
  done

  if [ "$stopping" = 1 ]; then
    # Give it a few seconds to leave, then force it.
    for _ in 1 2 3 4 5 6 7 8 9 10; do
      kill -0 "$child" 2>/dev/null || break
      sleep 0.5
    done
    kill -KILL "$child" 2>/dev/null
    wait "$child" 2>/dev/null
    break
  fi

  wait "$child"; rc=$?
  child=0
  ran=$(( $(date +%s) - started ))

  if [ "$rc" -eq 0 ] && [ "$restart_clean" = 0 ]; then
    log_event "$name: exited normally after ${ran}s - not restarting"
    if [ "$stop_all_clean" = 1 ]; then
      log_event "$name: closed on purpose - stopping the whole projection"
      quit_all=1
    fi
    break
  fi

  log_event "$name: stopped unexpectedly (exit $rc) after ${ran}s - restarting in ${backoff}s"
  { echo "--- last lines of $logfile:"; tail -n 15 "$logfile" | sed 's/^/    /'; } >> "$EVENT_LOG" 2>/dev/null
  sleep "$backoff" &
  wait $!
  export NEDERLAND_NO_GUIDE=1     # the touchscreen opens on the menu this time, not the staff guide
  # Quick failures back off (max 30 s); a long healthy run resets the delay.
  if [ "$ran" -ge 60 ]; then backoff=1; else backoff=$(( backoff * 2 > 30 ? 30 : backoff * 2 )); fi
done

log_event "$name: supervisor ended"

if [ "$quit_all" = 1 ]; then
  # Hand over to stop_all.sh (this supervisor is finished, so drop its pid file
  # first; stop_all then stops the other supervisors and anything left over).
  rm -f "$RUN_DIR/$name.pid"
  exec "$(dirname "$0")/stop_all.sh" > /dev/null 2>&1
fi

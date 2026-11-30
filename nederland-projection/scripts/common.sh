# shellcheck shell=bash
# Shared settings and helpers for the Nederland projection scripts.
# Source this file:  . "$(dirname "$0")/common.sh"

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OF_APP_DIR="${OF_APP_DIR:-$HOME/openFrameworks/apps/myApps/NederlandMapper}"
IMAGES_DIR="${NEDERLAND_IMAGES_DIR:-$HOME/Desktop/Nederland Layer Images}"

# Small files that must survive a reboot (event history). Per-run logs stay in
# /tmp (RAM) so the SD card is not worn by logging.
LOG_DIR="$PROJECT_DIR/logs"
EVENT_LOG="$LOG_DIR/events.log"
MAPPER_LOG=/tmp/nederland_mapper.log
CONTROLLER_LOG=/tmp/nederland_controller.log
LIVETEMP_LOG=/tmp/nederland_livetemp.log

# Pid files, locks and the heartbeat live in RAM.
RUN_DIR="${XDG_RUNTIME_DIR:-/tmp}/nederland"
HEARTBEAT_FILE="$RUN_DIR/mapper.heartbeat"

mkdir -p "$LOG_DIR" "$RUN_DIR" 2>/dev/null

# log_event "text" - one line in logs/events.log (kept under ~256 KB).
log_event() {
  if [ -f "$EVENT_LOG" ] && [ "$(stat -c %s "$EVENT_LOG" 2>/dev/null || echo 0)" -gt 262144 ]; then
    mv -f "$EVENT_LOG" "$EVENT_LOG.1"
  fi
  printf '%s %s\n' "$(date '+%F %T')" "$*" >> "$EVENT_LOG"
}

# supervisor_pid NAME - prints the pid of a running supervisor, or nothing.
supervisor_pid() {
  local f="$RUN_DIR/$1.pid" pid
  [ -f "$f" ] || return 1
  pid="$(cat "$f" 2>/dev/null)"
  [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null && echo "$pid"
}

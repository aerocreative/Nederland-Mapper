#!/bin/bash
# Stop and start the whole projection again.
DIR="$(cd "$(dirname "$0")" && pwd)"
"$DIR/stop_all.sh"
sleep 1
exec "$DIR/start_all.sh"

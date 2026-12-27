#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
DASH_PID_FILE="$ROOT_DIR/.cockpit-dashboard.pid"
if [[ -f "$DASH_PID_FILE" ]]; then
  PID="$(<"$DASH_PID_FILE")"
  kill "$PID" 2>/dev/null || true
  rm -f "$DASH_PID_FILE"
  echo "Dashboard desligado."
fi
"$ROOT_DIR/scripts/linux/stop_cockpit.sh"


#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
"$ROOT_DIR/scripts/linux/status_cockpit.sh"
DASH_PID_FILE="$ROOT_DIR/.cockpit-dashboard.pid"
if [[ -f "$DASH_PID_FILE" ]] && kill -0 "$(<"$DASH_PID_FILE")" 2>/dev/null; then
  echo "Dashboard ativo: PID $(<"$DASH_PID_FILE")"
else
  echo "Dashboard não está ativo."
fi


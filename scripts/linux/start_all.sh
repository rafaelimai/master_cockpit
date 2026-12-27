#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
VENV_DIR="${COCKPIT_VENV:-$ROOT_DIR/.venv}"
DASH_PID_FILE="$ROOT_DIR/.cockpit-dashboard.pid"
DASH_LOG_FILE="${COCKPIT_DASHBOARD_LOG_FILE:-$ROOT_DIR/dashboard.log}"

"$ROOT_DIR/scripts/linux/start_cockpit.sh"

if [[ -f "$DASH_PID_FILE" ]] && kill -0 "$(<"$DASH_PID_FILE")" 2>/dev/null; then
  echo "Dashboard já está em execução (PID $(<"$DASH_PID_FILE"))."
  exit 0
fi
if [[ ! -x "$VENV_DIR/bin/streamlit" ]]; then
  echo "Streamlit não encontrado. Execute scripts/linux/setup_cockpit.sh." >&2
  exit 1
fi
nohup "$VENV_DIR/bin/streamlit" run "$ROOT_DIR/src/master_cockpit/dashboard/app.py" \
  --server.address 127.0.0.1 --server.port "${COCKPIT_DASHBOARD_PORT:-8766}" \
  >>"$DASH_LOG_FILE" 2>&1 &
echo $! > "$DASH_PID_FILE"
echo "Dashboard iniciado em http://127.0.0.1:${COCKPIT_DASHBOARD_PORT:-8766} (PID $(<"$DASH_PID_FILE"))."


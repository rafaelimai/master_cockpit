#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
VENV_DIR="${COCKPIT_VENV:-$ROOT_DIR/.venv}"
PORT="${COCKPIT_DASHBOARD_PORT:-8766}"
if [[ ! -x "$VENV_DIR/bin/streamlit" ]]; then
  echo "Dependências não encontradas. Execute scripts/linux/setup_cockpit.sh." >&2
  exit 1
fi
cd "$ROOT_DIR"
exec "$VENV_DIR/bin/streamlit" run src/master_cockpit/dashboard/app.py --server.address 127.0.0.1 --server.port "$PORT"

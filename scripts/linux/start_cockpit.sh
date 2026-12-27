#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
VENV_DIR="${COCKPIT_VENV:-$ROOT_DIR/.venv}"
PID_FILE="${COCKPIT_PID_FILE:-$ROOT_DIR/.cockpit.pid}"
LOG_FILE="${COCKPIT_LOG_FILE:-$ROOT_DIR/cockpit.log}"
HOST="${COCKPIT_HOST:-127.0.0.1}"
PORT="${COCKPIT_PORT:-8765}"
if [[ -f "$PID_FILE" ]] && kill -0 "$(<"$PID_FILE")" 2>/dev/null; then echo "Já está em execução: PID $(<"$PID_FILE")"; exit 0; fi
if [[ ! -x "$VENV_DIR/bin/python" ]]; then
  echo "Ambiente virtual não encontrado: $VENV_DIR" >&2
  echo "Execute primeiro: $ROOT_DIR/scripts/linux/setup_cockpit.sh" >&2
  exit 1
fi
cd "$ROOT_DIR"
nohup "$VENV_DIR/bin/python" -m uvicorn master_cockpit.api.app:app --app-dir "$ROOT_DIR/src" --host "$HOST" --port "$PORT" >>"$LOG_FILE" 2>&1 &
echo $! > "$PID_FILE"
for _ in {1..20}; do
  if curl --silent --fail "http://$HOST:$PORT/health" >/dev/null 2>&1; then echo "Iniciado em http://$HOST:$PORT (PID $(<"$PID_FILE"))."; exit 0; fi
  sleep 0.25
done
echo "Não respondeu ao health check." >&2
exit 1

#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
PID_FILE="${COCKPIT_PID_FILE:-$ROOT_DIR/.cockpit.pid}"
HOST="${COCKPIT_HOST:-127.0.0.1}"
PORT="${COCKPIT_PORT:-8765}"
if [[ -f "$PID_FILE" ]] && kill -0 "$(<"$PID_FILE")" 2>/dev/null; then echo "Processo ativo: PID $(<"$PID_FILE")"; else echo "Processo não está ativo."; fi
if curl --silent --fail "http://$HOST:$PORT/health"; then echo; echo "Readiness: OK"; else echo "Readiness: indisponível"; fi

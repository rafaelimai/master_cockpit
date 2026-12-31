#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_DIR"

if [[ ! -x .venv/bin/python ]]; then
  echo "Erro: ambiente virtual ausente em $PROJECT_DIR/.venv" >&2
  exit 1
fi

if [[ ! -f config/config.toml ]]; then
  echo "Erro: config/config.toml não encontrado." >&2
  echo "Crie-o a partir de config/config.example.toml." >&2
  exit 1
fi

exec .venv/bin/uvicorn master_cockpit.api.app:create_app \
  --factory \
  --host "${COCKPIT_HOST:-127.0.0.1}" \
  --port "${COCKPIT_PORT:-8765}"

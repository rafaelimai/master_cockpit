#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
VENV_DIR="${COCKPIT_VENV:-$ROOT_DIR/.venv}"

if ! command -v python3 >/dev/null 2>&1; then
  echo "python3 não encontrado. Instale Python 3.12 ou superior." >&2
  exit 1
fi

if [[ ! -d "$VENV_DIR" ]]; then
  echo "Criando ambiente virtual em $VENV_DIR"
  python3 -m venv "$VENV_DIR"
fi

echo "Atualizando ferramentas de instalação"
"$VENV_DIR/bin/python" -m pip install --upgrade pip
echo "Instalando dependências"
"$VENV_DIR/bin/pip" install -r "$ROOT_DIR/requirements.txt"
echo "Ambiente preparado. Execute: $ROOT_DIR/scripts/linux/start_cockpit.sh"


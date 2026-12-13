#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077
mkdir -p secrets .cache
if [[ ! -e .env ]]; then
  python3 - <<'PY'
import secrets
from pathlib import Path
Path('.env').write_text('DB_PASSWORD=' + secrets.token_hex(24) + '\nDB_ROOT_PASSWORD=' + secrets.token_hex(24) + '\n')
PY
fi
docker compose build app
docker compose up -d db
# Este comando rechaza una base que ya tenga tablas; no se repite al reiniciar.
docker compose run --rm app python preparar_demo.py
docker compose up -d app nginx

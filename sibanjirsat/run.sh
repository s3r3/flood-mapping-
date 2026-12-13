#!/usr/bin/env bash
# Jalankan SIBanjirSat lokal: build frontend lalu layani lewat FastAPI.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"

PY="$ROOT/.venv/bin/python"
if [ ! -x "$PY" ]; then PY="$(command -v python3)"; fi
if ! "$PY" -c "import fastapi, uvicorn" >/dev/null 2>&1; then
  echo "FastAPI/uvicorn belum terpasang. Jalankan:" >&2
  echo "  uv pip install --python \"$PY\" fastapi uvicorn" >&2
  exit 1
fi

if [ ! -d "$HERE/frontend/dist" ]; then
  echo "[1/2] build frontend…"
  (cd "$HERE/frontend" && npm install && npm run build)
fi

echo "[2/2] jalankan API + frontend di http://127.0.0.1:8000"
cd "$HERE/backend"
exec "$PY" -m uvicorn app:app --host 127.0.0.1 --port 8000

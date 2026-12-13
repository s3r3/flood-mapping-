#!/usr/bin/env bash
# Mode pengembangan: FastAPI (8000) + Vite (5173, proxy /api).
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"
PY="$ROOT/.venv/bin/python"
if ! "$PY" -c "import fastapi, uvicorn" >/dev/null 2>&1; then
  PY="$(command -v python3)"
fi

(cd "$HERE/backend" && "$PY" -m uvicorn app:app --reload --port 8000) &
API_PID=$!
trap 'kill "$API_PID" 2>/dev/null || true' EXIT
cd "$HERE/frontend" && npm run dev

#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

resolve_python() {
  local candidate="$1"
  if [[ "$candidate" == */* ]]; then
    [[ -x "$candidate" ]] && printf '%s\n' "$candidate"
  else
    command -v "$candidate" 2>/dev/null || true
  fi
}

has_backend_deps() {
  "$1" - <<'PY' >/dev/null 2>&1
import fastapi
import httpx
import pydantic_settings
import sqlalchemy
import uvicorn
PY
}

if [[ -n "${GUARDFLOW_PYTHON:-}" ]]; then
  CANDIDATES=("$GUARDFLOW_PYTHON")
else
  CANDIDATES=(
    "$ROOT/.venv/bin/python"
    "$ROOT/backend/.venv/bin/python"
    python3
    python
  )
fi

PYTHON_EXE=""
for candidate in "${CANDIDATES[@]}"; do
  resolved="$(resolve_python "$candidate")"
  if [[ -n "$resolved" ]] && has_backend_deps "$resolved"; then
    PYTHON_EXE="$resolved"
    break
  fi
done

if [[ -z "$PYTHON_EXE" ]]; then
  cat >&2 <<'EOF'
GuardFlow smoke requires a Python environment with backend/requirements.txt installed.
Create .venv or backend/.venv, or set GUARDFLOW_PYTHON=/path/to/python before running this script.
EOF
  exit 2
fi

cd "$ROOT"
exec "$PYTHON_EXE" "$ROOT/scripts/asgi_smoke_test.py" "$@"

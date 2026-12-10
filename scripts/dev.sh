#!/usr/bin/env bash
# Start backend and frontend together (POSIX shells / Git Bash).
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"

if [[ -x "backend/.venv/bin/python" ]]; then
  python_bin=".venv/bin/python"
else
  python_bin=".venv/Scripts/python.exe"
fi

(cd backend && "../$python_bin" -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000) &
backend_pid=$!

cleanup() { kill "$backend_pid" 2>/dev/null || true; }
trap cleanup EXIT INT TERM

(cd frontend && npm run dev)

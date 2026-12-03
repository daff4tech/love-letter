#!/usr/bin/env bash
# Menjalankan D4-AI Studio dalam mode pengembangan (backend + Vite).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="${ROOT}/.venv/bin/python"
BACKEND_PORT="${D4AI_BACKEND_PORT:-8000}"
FRONTEND_PORT="${D4AI_FRONTEND_PORT:-5173}"

if [[ ! -x "${PY}" ]]; then
  echo "venv belum ada. Jalankan: python3 -m venv .venv && .venv/bin/pip install -r backend/requirements.txt" >&2
  exit 1
fi

cleanup() { kill "${BACK_PID:-}" "${FRONT_PID:-}" 2>/dev/null || true; }
trap cleanup EXIT INT TERM

( cd "${ROOT}/backend" && exec "${PY}" -m uvicorn app.main:app --host 0.0.0.0 --port "${BACKEND_PORT}" ) &
BACK_PID=$!

( cd "${ROOT}/frontend" && exec npm run dev -- --port "${FRONTEND_PORT}" ) &
FRONT_PID=$!

echo "Backend : http://localhost:${BACKEND_PORT}"
echo "Frontend: http://localhost:${FRONTEND_PORT}"
wait -n "${BACK_PID}" "${FRONT_PID}"

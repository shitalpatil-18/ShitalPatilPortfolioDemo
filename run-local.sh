#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"

# Load env vars from root .env
if [[ -f "$ROOT/.env" ]]; then
  export $(grep -v '^#' "$ROOT/.env" | xargs)
else
  echo "WARNING: .env not found at $ROOT/.env — services may fail to start"
fi

cleanup() {
  echo ""
  echo "Stopping all services..."
  kill "$AGENTS_PID" "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null || true
  wait "$AGENTS_PID" "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null || true
  echo "All services stopped."
}
trap cleanup EXIT INT TERM

# 1 — AI Agents (port 8000)
echo "Starting AI Agents on port 8000..."
cd "$ROOT/ai-agents"
if [[ ! -d ".venv" ]]; then
  echo "Creating Python virtual environment..."
  python3 -m venv .venv
fi
source .venv/bin/activate
echo "Installing/updating Python dependencies..."
pip install -q -r requirements.txt
.venv/bin/uvicorn main:app --reload --port 8000 &
AGENTS_PID=$!

# Wait for agents to be ready before starting backend
echo "Waiting for AI Agents to be ready..."
for i in $(seq 1 30); do
  if curl -sf http://localhost:8000/health >/dev/null 2>&1; then
    echo "AI Agents ready."
    break
  fi
  sleep 1
  if [[ $i -eq 30 ]]; then
    echo "ERROR: AI Agents did not become ready in time." >&2
    exit 1
  fi
done

# 2 — Backend (port 8080)
echo "Starting Backend on port 8080..."
cd "$ROOT/backend"
mvn spring-boot:run &
BACKEND_PID=$!

# Wait for backend to be ready before starting frontend
echo "Waiting for Backend to be ready..."
for i in $(seq 1 60); do
  if curl -sf http://localhost:8080/api/health >/dev/null 2>&1; then
    echo "Backend ready."
    break
  fi
  sleep 2
  if [[ $i -eq 60 ]]; then
    echo "ERROR: Backend did not become ready in time." >&2
    exit 1
  fi
done

# 3 — Frontend (Angular dev server, port 4200)
echo "Starting Frontend (Angular) on port 4200..."
cd "$ROOT/frontend-ng"
npx ng serve --port 4200 &
FRONTEND_PID=$!

echo ""
echo "All services running:"
echo "  Frontend  → http://localhost:4200"
echo "  Backend   → http://localhost:8080/api/health"
echo "  AI Agents → http://localhost:8000/health"
echo ""
echo "Press Ctrl+C to stop all services."

wait

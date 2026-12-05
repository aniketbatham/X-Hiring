#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"
PORT="${HIRETRACK_PORT:-8000}"

if [ ! -d "$FRONTEND_DIR/dist" ]; then
  echo "Building frontend production bundle..."
  (cd "$FRONTEND_DIR" && npm install && npm run build)
fi

if [ ! -x "$BACKEND_DIR/.venv/bin/python" ]; then
  echo "Creating Python virtual environment..."
  (cd "$BACKEND_DIR" && python3 -m venv .venv && .venv/bin/python -m pip install -r requirements.txt)
fi

LAN_IP=""
if command -v ipconfig >/dev/null 2>&1; then
  LAN_IP="$(ipconfig getifaddr en0 2>/dev/null || ipconfig getifaddr en1 2>/dev/null || true)"
fi

echo ""
echo "============================================"
echo "  HireTrack AI — Mac & Mobile App Server"
echo "============================================"
echo "  Mac App URL:     http://localhost:${PORT}"
if [ -n "$LAN_IP" ]; then
  echo "  Mobile (Wi-Fi):  http://${LAN_IP}:${PORT}"
  echo "  Tip (iPhone/Android): Open the Mobile URL on the same Wi-Fi"
  echo "  and tap Share -> Add to Home Screen (or Install App)."
fi
echo "  Press Ctrl+C to stop."
echo "============================================"
echo ""

# Open standalone app window on macOS after short delay
(
  sleep 1.5
  if [ -d "/Applications/Google Chrome.app" ]; then
    open -a "Google Chrome" --args "--app=http://localhost:${PORT}"
  elif command -v open >/dev/null 2>&1; then
    open "http://localhost:${PORT}"
  fi
) &

cd "$BACKEND_DIR"
exec .venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port "$PORT"

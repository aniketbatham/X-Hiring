#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
APP_PATH="$HOME/Applications/HireTrack AI.app"

mkdir -p "$HOME/Applications"
rm -rf "$APP_PATH"

osacompile -o "$APP_PATH" -e "tell application \"Terminal\"
    activate
    do script \"cd '${ROOT_DIR}' && ./scripts/start_app.sh\"
end tell"

echo "Installed macOS launcher at: $APP_PATH"
echo "You can now open 'HireTrack AI' from Spotlight or ~/Applications."

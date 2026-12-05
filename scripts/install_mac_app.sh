#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
APP_DEST="$HOME/Applications/HireTrack AI.app"

echo "Building HireTrackAI-macOS (Release) with Xcode..."
xcodebuild \
  -project "$ROOT_DIR/apple/HireTrackAI.xcodeproj" \
  -scheme HireTrackAI-macOS \
  -configuration Release \
  -derivedDataPath "$ROOT_DIR/apple/DerivedData" \
  build >/dev/null

mkdir -p "$HOME/Applications"
rm -rf "$APP_DEST"
cp -R "$ROOT_DIR/apple/DerivedData/Build/Products/Release/HireTrack AI.app" "$APP_DEST"

echo "Installed native Xcode macOS app at: $APP_DEST"
echo "You can now launch 'HireTrack AI' from Spotlight or ~/Applications."

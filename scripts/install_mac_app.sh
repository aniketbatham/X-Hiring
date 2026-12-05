#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
APP_DEST="/Applications/X Hiring.app"

echo "Building X Hiring (macOS Release) with Xcode..."
xcodebuild \
  -project "$ROOT_DIR/apple/HireTrackAI.xcodeproj" \
  -scheme HireTrackAI-macOS \
  -configuration Release \
  -derivedDataPath "$ROOT_DIR/apple/DerivedData" \
  build >/dev/null

rm -rf "$HOME/Applications/HireTrack AI.app" "$HOME/Applications/X Hiring.app" "$APP_DEST"
cp -R "$ROOT_DIR/apple/DerivedData/Build/Products/Release/X Hiring.app" "$APP_DEST"

echo "Installed native Xcode macOS app at: $APP_DEST"
echo "You can now launch 'X Hiring' from /Applications, Launchpad, or Spotlight."

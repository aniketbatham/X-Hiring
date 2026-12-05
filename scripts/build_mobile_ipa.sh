#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BUILD_DIR="$ROOT_DIR/apple/build"
ARCHIVE_PATH="$BUILD_DIR/X Hiring.xcarchive"
PAYLOAD_DIR="$BUILD_DIR/Payload"
IPA_PATH="$BUILD_DIR/X-Hiring-iOS.ipa"

mkdir -p "$BUILD_DIR"
rm -rf "$ARCHIVE_PATH" "$PAYLOAD_DIR" "$IPA_PATH"

echo "Building X Hiring (iOS device) with Xcode..."
xcodebuild \
  -project "$ROOT_DIR/apple/HireTrackAI.xcodeproj" \
  -scheme HireTrackAI-iOS \
  -configuration Release \
  -destination "generic/platform=iOS" \
  -derivedDataPath "$ROOT_DIR/apple/DerivedData" \
  CODE_SIGN_IDENTITY="" CODE_SIGNING_REQUIRED=NO CODE_SIGNING_ALLOWED=NO \
  build >/dev/null

mkdir -p "$PAYLOAD_DIR"
cp -R "$ROOT_DIR/apple/DerivedData/Build/Products/Release-iphoneos/X Hiring.app" "$PAYLOAD_DIR/"
(cd "$BUILD_DIR" && zip -qry "$IPA_PATH" Payload)
rm -rf "$PAYLOAD_DIR"

echo "Built unsigned iOS package: $IPA_PATH"
echo "To install on a physical iPhone:"
echo "  1. Open apple/HireTrackAI.xcodeproj in Xcode, pick your iPhone + Apple ID Team, and press Run (or sideload $IPA_PATH via AltStore/Sideloadly)."
echo "  2. Or open https://x-hiring.vercel.app on iPhone Safari / Android Chrome -> Add to Home Screen."

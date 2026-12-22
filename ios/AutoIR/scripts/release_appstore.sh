#!/usr/bin/env bash
set -euo pipefail

# One-click App Store Archive & Upload script (run after installing Xcode + setting APPLE_TEAM_ID)
cd "$(dirname "$0")/.."

: "${APPLE_TEAM_ID:?Set APPLE_TEAM_ID (e.g. export APPLE_TEAM_ID=ABCDE12345)}"
: "${ASC_KEY_ID:?Set App Store Connect API Key ID}"
: "${ASC_ISSUER_ID:?Set App Store Connect Issuer ID}"
: "${ASC_KEY_PATH:?Set path to AuthKey_XXXX.p8}"

echo "1. Generating Xcode project..."
xcodegen generate

echo "2. Archiving AutoIR for iOS / iPadOS..."
xcodebuild archive \
  -project AutoIR.xcodeproj \
  -scheme AutoIR \
  -configuration Release \
  -destination "generic/platform=iOS" \
  -archivePath build/AutoIR.xcarchive \
  DEVELOPMENT_TEAM="$APPLE_TEAM_ID" \
  -allowProvisioningUpdates

echo "3. Exporting & Uploading to App Store Connect..."
sed "s/YOUR_APPLE_TEAM_ID/$APPLE_TEAM_ID/g" ExportOptions.plist > build/ExportOptions.resolved.plist
xcodebuild -exportArchive \
  -archivePath build/AutoIR.xcarchive \
  -exportOptionsPlist build/ExportOptions.resolved.plist \
  -exportPath build/export \
  -authenticationKeyPath "$ASC_KEY_PATH" \
  -authenticationKeyID "$ASC_KEY_ID" \
  -authenticationKeyIssuerID "$ASC_ISSUER_ID" \
  -allowProvisioningUpdates

echo "Done! Check TestFlight / App Store Connect in ~5 minutes."

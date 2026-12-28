#!/bin/bash
# Run on the Mac after installing Xcode. Makes the Xcode project and opens it.
set -euo pipefail
cd "$(dirname "$0")"
if ! xcodebuild -version >/dev/null 2>&1; then echo "Install Xcode from the App Store and open it once, then run this again."; exit 1; fi
if [ ! -x tools/xcodegen/bin/xcodegen ]; then
  mkdir -p tools
  curl -fsSL -o tools/xcodegen.zip https://github.com/yonaskolb/XcodeGen/releases/latest/download/xcodegen.zip
  unzip -q -o tools/xcodegen.zip -d tools
fi
tools/xcodegen/bin/xcodegen generate
open PostPass.xcodeproj

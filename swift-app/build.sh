#!/bin/bash
# Builds Debrief.app for this Mac (no Xcode needed).
#   ./build.sh           build it into swift-app/build/
#   ./build.sh install   also copy it into your Applications folder
set -e
cd "$(dirname "$0")"
APP=build/Debrief.app
rm -rf "$APP"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources" build/icon.iconset

# Some Macs have a leftover duplicate file in Apple's command line tools that breaks
# every build. If it's there, tell the compiler to treat it as empty.
TOOLS=/Library/Developer/CommandLineTools/usr/include/swift
FIX=()
if [ -f "$TOOLS/module.modulemap" ] && [ -f "$TOOLS/bridging.modulemap" ]; then
  : > build/empty.modulemap
  echo "{\"version\":0,\"roots\":[{\"name\":\"$TOOLS\",\"type\":\"directory\",\"contents\":[{\"name\":\"module.modulemap\",\"type\":\"file\",\"external-contents\":\"$PWD/build/empty.modulemap\"}]}]}" > build/fix.yaml
  FIX=(-vfsoverlay build/fix.yaml -Xcc -ivfsoverlay -Xcc build/fix.yaml)
fi

# 1. Compile all the Swift files into one program.
swiftc -O -parse-as-library -swift-version 5 -target arm64-apple-macos14.0 ${FIX[@]+"${FIX[@]}"} \
  -o "$APP/Contents/MacOS/Debrief" Sources/Debrief/*.swift

# 2. Add the app's info, icon and the fake sample data.
cp Info.plist "$APP/Contents/Info.plist"
cp ../sample_data/* Fonts/*.ttf "$APP/Contents/Resources/"
for size in 16 32 128 256 512; do
  sips -z $size $size ../icon.png --out build/icon.iconset/icon_${size}x${size}.png >/dev/null
done
iconutil -c icns build/icon.iconset -o "$APP/Contents/Resources/icon.icns"

# 3. Sign it for this Mac only, then run the quick tests.
codesign --force --sign - "$APP"
"$APP/Contents/MacOS/Debrief" --check | grep FAIL && exit 1
echo "Built $APP"

if [ "$1" = "install" ]; then
  rm -rf /Applications/Debrief.app
  cp -R "$APP" /Applications/
  echo "Installed in Applications"
fi

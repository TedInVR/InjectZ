#!/bin/bash
set -euo pipefail
repo="$(cd "$(dirname "$0")/.." && pwd)"
if [[ "$(uname -s)" != Darwin ]]; then echo 'This build requires macOS.'; exit 1; fi
if ! /usr/bin/xcrun --find swiftc >/dev/null 2>&1; then echo 'Install Xcode Command Line Tools first.'; exit 1; fi
build="$repo/build/InjectZ-$(date +%Y%m%d-%H%M%S)-$$"
stage="$build/InjectZ"
app="$stage/InjectZ.app"
mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources" "$stage/Development/Reframe" "$stage/Development/IW3"
cp "$repo/App/InjectZ.swift" "$stage/InjectZ.swift"
cp "$repo/SHARP/"*.py "$stage/"
for file in "$repo/Reframe/"*; do [[ ! -f "$file" ]] || cp "$file" "$stage/Development/Reframe/"; done
cp "$repo/IW3/photo_iw3.py" "$repo/IW3/video_gui.py" "$repo/IW3/model_manager.py" "$stage/Development/IW3/"
cp "$repo/IW3/create_layered_psd.py" "$stage/Development/"
cp "$repo/IW3/IW3Settings.json" "$repo/IW3/IW3SettingHelp.json" "$stage/"
cp "$repo/Assets/InjectZ.icns" "$repo/Assets/InjectZHeader.png" "$app/Contents/Resources/"
cp "$repo/Assets/InjectZ_User_Guide.html" "$app/Contents/Resources/"
/usr/bin/ditto "$repo/Assets/AudioAlerts" "$app/Contents/Resources/AudioAlerts"
/usr/bin/ditto "$repo/SHARPDepthEditor" "$stage/Development/SHARPDepthEditor"
mkdir -p "$stage/Development/Updater"
cp "$repo/Setup/injectz_update.py" "$stage/Development/Updater/"
/usr/bin/swiftc -O "$stage/InjectZ.swift" -o "$app/Contents/MacOS/InjectZ" -framework Cocoa -framework UniformTypeIdentifiers -framework ApplicationServices -framework WebKit -framework Quartz
/usr/bin/swiftc -O "$stage/Development/Reframe/LibraryGuard.swift" -o "$stage/Development/Reframe/LibraryGuard" -framework Cocoa
/bin/cat > "$app/Contents/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleIdentifier</key><string>com.injectz.app.dev</string>
<key>CFBundleExecutable</key><string>InjectZ</string>
<key>CFBundleName</key><string>Inject Z</string>
<key>CFBundleDisplayName</key><string>Inject Z</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleIconFile</key><string>InjectZ</string>
<key>CFBundleShortVersionString</key><string>0.3.35</string>
<key>CFBundleVersion</key><string>0.3.35</string>
<key>LSMinimumSystemVersion</key><string>13.0</string>
<key>NSHighResolutionCapable</key><true/>
<key>NSAppleEventsUsageDescription</key><string>Inject Z controls Photos to create and export stereo working images.</string>
</dict></plist>
PLIST
/usr/bin/plutil -lint "$app/Contents/Info.plist"
echo "Built development staging folder: $stage"
echo 'Not installed or distribution-signed. Dependencies and models must be prepared separately.'
echo 'Read Docs/SETUP.md before using this staged build; do not replace a working app with it.'



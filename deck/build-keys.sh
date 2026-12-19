#!/bin/bash
# Builds one tiny app per deck command into deck/build/keys/. Each app opens tempu-deck://<command> and exits.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; out="$here/build/keys"; mkdir -p "$out"
for c in open record play start back4 next4 loop undo redo keep discard compare send dictate save export mixer recover; do
  app="$out/$c.app"; rm -rf "$app"; mkdir -p "$app/Contents/MacOS"
  cc -Os -DURL="\"tempu-deck://$c\"" "$here/key.c" -o "$app/Contents/MacOS/key"
  cat > "$app/Contents/Info.plist" <<P
<?xml version="1.0" encoding="UTF-8"?>
<plist version="1.0"><dict><key>CFBundleExecutable</key><string>key</string><key>CFBundleIdentifier</key><string>studio.tempu.deck.$c</string><key>CFBundleName</key><string>$c</string><key>CFBundlePackageType</key><string>APPL</string><key>LSUIElement</key><true/></dict></plist>
P
  codesign --force --sign - "$app" 2>/dev/null
done
echo "built $(ls "$out" | wc -l | tr -d ' ') key apps in $out"

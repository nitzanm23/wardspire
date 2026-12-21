#!/usr/bin/env bash
# WardSpire: packs dist/WardSpire.app into a disk image, next to a shortcut to Applications, so
# installing is one drag. Run from the repository root after PyInstaller:
#
#     packaging/macos/make-dmg.sh WardSpire-macOS-AppleSilicon.dmg
#
# The image goes to installers/. The app is signed ad hoc by PyInstaller, not with a Developer
# ID, so macOS asks once before the first launch (the product page explains the steps).
set -euo pipefail

name="$1"
stage="$(mktemp -d)"
trap 'rm -rf "$stage"' EXIT

cp -R dist/WardSpire.app "$stage/"
ln -s /Applications "$stage/Applications"
mkdir -p installers
hdiutil create -volname WardSpire -srcfolder "$stage" -fs HFS+ -format UDZO -ov "installers/$name"
echo "Made installers/$name"

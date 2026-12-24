#!/bin/sh
# Packs both programs from build/ with the licenses they need, as build/dist/markitdown-NAME.tar.gz,
# or .zip for Windows. Run it after ./release.sh.
#
#     ./package.sh linux-x86_64 | linux-arm64 | macos-arm64 | macos-x86_64 | windows-x86_64
set -eu
cd "$(dirname "$0")"
name=markitdown-$1
case $1 in windows-*) suffix=.exe ;; *) suffix= ;; esac
blood=$HOME/.blood/default
dir=build/dist/$name
rm -rf "$dir" "$dir.tar.gz" "$dir.zip"
mkdir -p "$dir/licenses/blood"
install -m 755 "build/markitdown$suffix" "build/markitdown-mcp$suffix" "$dir/"
cp LICENSE "$dir/"
cp THIRD_PARTY_NOTICES "$dir/licenses/"
cp pkg/sniff/NOTICE "$dir/licenses/NOTICE-magika"
cp "$blood/LICENSE" "$blood/THIRD-PARTY-NOTICES.md" "$blood/UNICODE-LICENSE.txt" "$dir/licenses/blood/"
cd build/dist
case $1 in
    windows-*) zip -qr "$name.zip" "$name" ;;
    # Without COPYFILE_DISABLE, macOS adds a ._ file for each file with extended attributes.
    *) COPYFILE_DISABLE=1 tar -czf "$name.tar.gz" "$name" ;;
esac
rm -rf "$name"
ls "$PWD/$name".*

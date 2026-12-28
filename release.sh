#!/bin/sh
# Builds both programs with a profile of the command converting testdata, which makes them smaller
# in memory and a little faster than `blood build` alone. Needs llvm-profdata, which is part of LLVM.
#
#     ./release.sh [TARGET]
#
# With a TARGET, the profile is still recorded on this machine. For Windows, from Linux:
#
#     LIB=$(./windows-sdk.sh ~/.cache/windows-sdk) ./release.sh x86_64-pc-windows-msvc
set -eu
cd "$(dirname "$0")"
target=${1:-}
case $target in *windows*) suffix=.exe ;; *) suffix= ;; esac
# Linking for Intel Macs fails without it: https://github.com/anomalyco/blood/issues/179
case $target in x86_64-apple-darwin) lto="--lto full" ;; *) lto= ;; esac
if [ "$(uname)" = Darwin ]; then
    profdata=${LLVM_PROFDATA:-$(xcrun --find llvm-profdata)}
else
    clang=$(readlink -f "$(command -v "${BLOOD_CC:-clang}")")
    profdata=${LLVM_PROFDATA:-$(dirname "$clang")/llvm-profdata}
fi
[ -x "$profdata" ] || { echo "no llvm-profdata at $profdata: set LLVM_PROFDATA" >&2; exit 2; }
# macOS 26 and older have no `timeout`.
limit="timeout 60"
command -v timeout >/dev/null || limit=
work=$PWD/build/profile
rm -rf "$work"
mkdir -p "$work"

blood build markitdown.cli.main --pgo generate="$work" -o "$work/markitdown"
# Every run adds its counts to one of eight files. Some of the inputs are damaged on purpose. Audio
# is left out because converting it asks a web service for a transcript.
export LLVM_PROFILE_FILE="$work/%8m.profraw" EXIFTOOL_PATH=
find testdata -path testdata/expected -prune -o -type f ! -name '*.wav' ! -name '*.mp3' ! -name '*.m4a' -print0 |
    xargs -0 -n 1 -P 8 $limit "$work/markitdown" >/dev/null 2>&1 || true
"$profdata" merge -o "$work/profdata" "$work"/*.profraw

if [ -n "${LINUX_SYSROOT:-}" ]; then
    export BLOOD_CC="$LINUX_SYSROOT/clang" BLOOD_DIRECT_LD=0
fi
blood build markitdown.cli.main ${target:+--target "$target"} $lto --pgo use="$work/profdata" -o "build/markitdown$suffix"
blood build markitdown.mcp.main ${target:+--target "$target"} $lto --pgo use="$work/profdata" -o "build/markitdown-mcp$suffix"
rm -rf "$work"

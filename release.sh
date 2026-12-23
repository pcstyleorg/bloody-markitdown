#!/bin/sh
# Builds both programs with a profile of the command converting testdata, which makes them smaller
# in memory and a little faster than `blood build` alone. Needs llvm-profdata, which is part of LLVM.
#
#     ./release.sh
set -eu
cd "$(dirname "$0")"
clang=$(readlink -f "$(command -v "${BLOOD_CC:-clang}")")
profdata=${LLVM_PROFDATA:-$(dirname "$clang")/llvm-profdata}
[ -x "$profdata" ] || { echo "no llvm-profdata at $profdata: set LLVM_PROFDATA" >&2; exit 2; }
work=$PWD/build/profile
rm -rf "$work"
mkdir -p "$work"

blood build markitdown.cli.main --pgo generate="$work" -o "$work/markitdown"
# Every run adds its counts to one of eight files. Some of the inputs are damaged on purpose. Audio
# is left out because converting it asks a web service for a transcript.
export LLVM_PROFILE_FILE="$work/%8m.profraw" EXIFTOOL_PATH=
find testdata -path testdata/expected -prune -o -type f ! -name '*.wav' ! -name '*.mp3' ! -name '*.m4a' -print0 |
    xargs -0 -n 1 -P 8 timeout 60 "$work/markitdown" >/dev/null 2>&1 || true
"$profdata" merge -o "$work/profdata" "$work"/*.profraw

blood build markitdown.cli.main --pgo use="$work/profdata" -o build/markitdown
blood build markitdown.mcp.main --pgo use="$work/profdata" -o build/markitdown-mcp
rm -rf "$work"

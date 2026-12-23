#!/bin/sh
# Converts every file in testdata/files with the built program, and lists each one whose output is
# not the same, byte for byte, as what the original gave (testdata/expected).
#
#     blood build markitdown.cli.main -o build/markitdown
#     testdata/compare.sh [program] [name...]
#
# The new outputs stay in build/compare, named like the expected ones.
set -u
root=$(cd "$(dirname "$0")/.." && pwd)
program=${1:-$root/build/markitdown}
case $program in /*) ;; *) program=$PWD/$program ;; esac
[ $# -gt 0 ] && shift
[ -x "$program" ] || { echo "no program at $program: build it first" >&2; exit 2; }
expected=$root/testdata/expected
out=$root/build/compare
rm -rf "$out"
mkdir -p "$out"
# The expected files were made on a machine without exiftool. An empty path turns it off.
export EXIFTOOL_PATH=
# The ZIP converter prints the path it was given, and the expected files hold bare names.
cd "$root/testdata/files" || exit 2
# macOS 26 and older have no `timeout`.
limit="timeout 120"
command -v timeout >/dev/null || limit=

total=0
different=0

# compare NAME OUTPUT-SUFFIX [OPTION]
compare() {
    want=$expected/$1$2
    got=$out/$1$2
    total=$((total + 1))
    $limit "$program" ${3:+"$3"} "$1" -o "$got.md" </dev/null >"$got.stdout" 2>"$got.stderr"
    status=$?
    if [ -e "$want.error" ]; then
        # The exception's name and text, without the module that a traceback puts before the name.
        sed -e '1s/^[a-z_.0-9]*\.\([A-Z]\)/\1/' -e '1s/: /\n/' "$got.stderr" >"$got.error"
        [ $status -eq 1 ] && cmp -s "$want.error" "$got.error" && return
    elif [ $status -eq 0 ] && cmp -s "$want.md" "$got.md"; then
        return
    fi
    different=$((different + 1))
    if [ $status -ne 0 ]; then
        echo "$1${3:+ $3}: status $status: $(head -c 300 "$got.stderr" | tr '\n' ' ')"
    else
        echo "$1${3:+ $3}: output differs"
    fi
}

[ $# -gt 0 ] || set -- *
for name; do
    compare "$name" ""
    for kept in "$expected/$name.keep-data-uris".*; do
        [ -e "$kept" ] && compare "$name" .keep-data-uris --keep-data-uris
    done
done
echo "$((total - different)) of $total match"
[ $different -eq 0 ]

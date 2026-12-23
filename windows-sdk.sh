#!/bin/sh
# Downloads Microsoft's import libraries into DIR, unless they are there, and prints the value of LIB
# that lets `blood build --target x86_64-pc-windows-msvc` link on Linux. Running it accepts
# Microsoft's license for them: https://go.microsoft.com/fwlink/?LinkId=2086102
#
#     LIB=$(./windows-sdk.sh ~/.cache/windows-sdk) blood build markitdown.cli.main \
#         --target x86_64-pc-windows-msvc -o build/markitdown.exe
set -eu
mkdir -p "$1"
dir=$(cd "$1" && pwd)
if [ ! -d "$dir/hybrid" ]; then
    name=xwin-0.10.0-x86_64-unknown-linux-musl
    curl -fsSL -o "$dir/$name.tar.gz" "https://github.com/Jake-Shadle/xwin/releases/download/0.10.0/$name.tar.gz"
    echo "d870eb4b2f390878af6da1ccd3cf321d22fcb72720984853b4be732ae597fc88  $dir/$name.tar.gz" | sha256sum -c - >&2
    tar -xzf "$dir/$name.tar.gz" -C "$dir" --strip-components=1 "$name/xwin"
    "$dir/xwin" --accept-license --http-retry 3 --temp splat --output "$dir/sdk" >&2
    rm -rf "$dir/xwin" "$dir/$name.tar.gz" "$dir/sdk/crt/include" "$dir/sdk/sdk/include"
    # Blood links the C runtime as DLLs, and Windows does not come with VCRUNTIME140.dll. These names
    # link that part into the program and leave the rest to the DLLs that are part of Windows 10.
    mkdir "$dir/hybrid.new"
    ln -s ../sdk/crt/lib/x86_64/libcmt.lib "$dir/hybrid.new/msvcrt.lib"
    ln -s ../sdk/crt/lib/x86_64/libvcruntime.lib "$dir/hybrid.new/vcruntime.lib"
    ln -s ../sdk/sdk/lib/ucrt/x86_64/ucrt.lib "$dir/hybrid.new/libucrt.lib"
    mv "$dir/hybrid.new" "$dir/hybrid"
fi
echo "$dir/hybrid;$dir/sdk/crt/lib/x86_64;$dir/sdk/sdk/lib/um/x86_64;$dir/sdk/sdk/lib/ucrt/x86_64"

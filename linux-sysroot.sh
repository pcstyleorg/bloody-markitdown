#!/bin/sh
# Keep the compiler on the build host. Link only the shipped programs against Debian 9's glibc.
set -eu
case $(uname -m) in
    x86_64) arch=amd64
        libc=c4602def4345f4db0e04a6d6164c7aa35656a5a45092dea74e601fa7b90300d2
        dev=3e7655930adc6ed69ddb1c263ef6fa428590e19479863785adc723367f6bf21d ;;
    aarch64) arch=arm64
        libc=7efb2dfdafb751cd8cd8cebe2aa5ad232acf60a35d36e47bb2972a7365bc0098
        dev=04a859d6763012e1c43d47f3f58d713c6f39da9030a441d6423a470d207bf8cc ;;
    *) exit 1 ;;
esac
mkdir -p build/sysroot
cd build/sysroot
for pkg in libc6 libc6-dev; do
    file=${pkg}_2.24-11+deb9u4_$arch.deb
    curl -fsSL --retry 3 "https://archive.debian.org/debian/pool/main/g/glibc/$file" -o "$file"
    hash=$libc
    if [ "$pkg" = libc6-dev ]; then hash=$dev; fi
    echo "$hash  $file" | sha256sum -c -
    dpkg-deb -x "$file" .
done
# The development packages use absolute symlinks which would reach into the host.
triplet=$(uname -m)-linux-gnu
ln -sfn "../../../lib/$triplet/libm.so.6" "usr/lib/$triplet/libm.so"
ln -sfn "../../../lib/$triplet/libdl.so.2" "usr/lib/$triplet/libdl.so"
clang -O2 -c ../../.github/linux-compat.c -o compat.o
cat > clang <<'EOF'
#!/bin/sh
for arg do
    case $arg in -c|-S|-E|-shared|--version|-print-*|-dumpmachine|-###) exec clang "$@" ;; esac
done
root=$(dirname "$0")
triplet=$(uname -m)-linux-gnu
lib=$root/usr/lib/$triplet
exec clang --sysroot="$root" --gcc-toolchain=/usr -static-libgcc -B"$lib" -L"$lib" "$@" \
    -Wl,-z,nopack-relative-relocs,--wrap=posix_spawn_file_actions_addchdir_np \
    "$root/compat.o" -lpthread "$root/lib/$triplet/libdl.so.2"
EOF
chmod +x clang

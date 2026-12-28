---
title: Development
---

## Build

You need Blood 0.0.25 and Clang 16 or newer.

```sh
blood pkg fetch
blood build markitdown.cli.main -o build/markitdown
blood build markitdown.mcp.main -o build/markitdown-mcp
```

`./release.sh` builds the same two programs with a profile of the files in `testdata`. They take about a fifth less memory and 5 to 15% less time. It also needs `llvm-profdata`, which is part of LLVM.

To reproduce the Linux release on Ubuntu, run `./linux-sysroot.sh` followed by `LINUX_SYSROOT="$PWD/build/sysroot" ./release.sh`. This links against glibc 2.24 without replacing the system libraries.

The Windows release is built on Linux. `windows-sdk.sh` downloads Microsoft's import libraries for that, which means accepting [their license](https://go.microsoft.com/fwlink/?LinkId=2086102):

```sh
LIB=$(./windows-sdk.sh ~/.cache/windows-sdk) ./release.sh x86_64-pc-windows-msvc
```

On a Mac, `./release.sh x86_64-apple-darwin` builds for Intel processors.

## Test

```sh
blood lint
blood test
testdata/compare.sh
```

`compare.sh` converts every file in `testdata/files` with the built program and compares the result with what the original printed. `testdata/generate.py` writes those expected files.

The original cannot read the added formats. They were checked against what it prints for the same documents saved in a format that it reads.

The tests named `*_props_tests.blood` and `damaged_tests.blood` use Blood's `verify` package. They check rules over drawn input, for example that a changed byte in a ZIP file never gives wrong contents and that no damaged file traps the program. Functions also state what they need and promise in contracts (`requires` and `ensures`). The program checks them as it runs, and Blood's compiler uses them to prove bounds and arithmetic checks as it builds: 78% of those are proved, and the rest stay in the program. `blood profile markitdown.archive --prove` lists both kinds.

Every push runs all of this on Linux and macOS, and `compare.sh` on Windows and with the Intel Mac program.

## Website

From `site/`, run `npm ci` and `npm run build` with Node.js 24. Serve `dist/` at the site root. Blume builds the pages in `docs/` under `/docs` and the download page lives at `/`.

## Release

Set `markitdown.VERSION`, add a section for it to `CHANGELOG.md`, and push a tag such as `v0.3.0`. `.github/workflows/release.yml` then builds the packages, runs each on its own system, and publishes them if every output matches. After publication, update the version and archive sizes in `site/index.html`.

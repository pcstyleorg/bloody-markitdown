---
title: Installation
---

The [latest release](https://github.com/pcstyleorg/bloody-markitdown/releases/latest) has both programs, `markitdown` and `markitdown-mcp`, for five systems:

| System | File | Needs |
|---|---|---|
| Linux | `markitdown-linux-x86_64.tar.gz` | glibc 2.24 or newer, including Amazon Linux 2 |
| Linux on ARM | `markitdown-linux-arm64.tar.gz` | the same, and a processor such as AWS Graviton2, Raspberry Pi 5 or newer |
| Mac with Apple silicon | `markitdown-macos-arm64.tar.gz` | macOS 15 or newer |
| Mac with an Intel processor | `markitdown-macos-x86_64.tar.gz` | macOS 15 or newer |
| Windows | `markitdown-windows-x86_64.zip` | 64-bit Windows 10 or newer |

The x86_64 programs need a processor with AVX2, such as an Intel Haswell, an AMD Zen or anything newer. The programs are not signed, so macOS blocks them if a browser downloaded them. Allow them with `xattr -d com.apple.quarantine markitdown markitdown-mcp`.

On AWS Lambda, match the archive to the function's architecture. Put the executable in your deployment package with mode `755`. In Node.js, call `execFile` with the file path as an argument. Releases test both programs in the Lambda Node.js 18 container. On glibc older than 2.29 the optional Azure CLI login method is unavailable because it needs to change the child process's working directory.

As with the original, audio other than WAV needs `ffmpeg`. The metadata of pictures and audio needs nothing: the port reads it itself, and asks an installed `exiftool` only about files that hold something it does not know.

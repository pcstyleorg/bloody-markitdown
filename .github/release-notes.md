Each download holds two programs that need no Python: `markitdown`, the command, and `markitdown-mcp`, the MCP server.

| System | File | Needs |
|---|---|---|
| Linux | `markitdown-linux-x86_64.tar.gz` | glibc 2.24 or newer, including Amazon Linux 2 |
| Linux on ARM | `markitdown-linux-arm64.tar.gz` | the same, and a processor such as AWS Graviton2, Raspberry Pi 5 or newer |
| Mac with Apple silicon | `markitdown-macos-arm64.tar.gz` | macOS 15 or newer |
| Mac with an Intel processor | `markitdown-macos-x86_64.tar.gz` | macOS 15 or newer |
| Windows | `markitdown-windows-x86_64.zip` | 64-bit Windows 10 or newer |

The x86_64 programs need a processor with AVX2. `SHA256SUMS.txt` has the checksums.

The programs are not signed. If a browser downloaded them, macOS blocks them until you run `xattr -d com.apple.quarantine markitdown markitdown-mcp`.

On all five systems the output is byte for byte what the original gives for its own test files. See [timings](https://bloody-markitdown.vercel.app/docs/performance) and [known differences](https://bloody-markitdown.vercel.app/docs/formats). HTTPS here uses Blood's TLS, which is unaudited, so do not send secrets through it.

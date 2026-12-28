# MarkItDown in Blood

[MarkItDown](https://github.com/microsoft/markitdown) turns files into Markdown. This is a port of version 0.1.10 plus [the DOCX equation fix](https://github.com/microsoft/markitdown/commit/3ad018d) from Python to [Blood](https://github.com/anomalyco/blood). It builds two native programs that need no Python, and prints the same Markdown as the original for nearly every file. [Differences](#differences-from-the-original) lists the exceptions.

It reads PDF, Word, PowerPoint, Excel (`.xlsx` and `.xls`), Outlook messages, EPUB, HTML, Wikipedia, Bing and YouTube pages, RSS and Atom, CSV, Jupyter notebooks, images, audio, ZIP files and plain text.

It also reads formats that the original refuses:

- OpenDocument text, spreadsheets and presentations (`.odt`, `.ods`, `.odp`)
- Word and PowerPoint files from before 2007 (`.doc`, `.ppt`)
- binary Excel workbooks (`.xlsb`)
- `.tar` archives, and anything compressed with gzip, bzip2 or xz
- GIF, WebP, TIFF, BMP, HEIC and AVIF pictures, and FLAC, Ogg, AAC, AIFF and WMA audio

Inside a ZIP file, the original leaves such formats out, and this port shows them.

## Download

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

## Use

The options are the original's; `--help` lists them.

```sh
build/markitdown report.pdf -o report.md
build/markitdown https://example.com/
build/markitdown -x csv < table
```

`build/markitdown-mcp` is the MCP server. It speaks over standard input and output, or over HTTP with `--http`.

From Blood, depend on the `markitdown` package:

```
pub fn main() fails { markitdown.core.Error, markitdown.net.Error, std.sys.IoError } {
    provide { std.sys.Host, std.tasks.PoolTasks, http.DnsLookup, http.ClientFetch(markitdown.net.client_config()), markitdown.core.Llm.None } {
        let md = markitdown.MarkItDown.new()
        let got = md.convert("report.pdf", markitdown.core.StreamInfo {}, markitdown.core.Options.default())?
        std.sys.Stdio.write_out(got.markdown)?
    }
}
```

Image captions and OCR need a vision model. Provide `markitdown.llm.Live(config)` in place of `Llm.None`. As in the original, the command line cannot set one.

## Speed

On [native Linux ARM64](https://github.com/pcstyleorg/bloody-markitdown/actions/runs/52330561348), v0.3.3 converted 32 files with identical output **28.6× faster** than Microsoft MarkItDown 0.1.10 with Python already running. The benchmark ran on a GitHub Neoverse N2 runner, not AWS Lambda.

| Linux machine and file set | Python CLI | Python already running | Blood CLI |
|---|---:|---:|---:|
| ARM64, 32 files with identical output | 24.12 s | 2.39 s | 84 ms |
| ARM64, all 35 files | 26.61 s | 2.88 s | 94 ms |
| x86_64, all 35 files, v0.3.3 | 42.92 s | 4.67 s | 142 ms |
| x86_64, 133 files, v0.3.1 | 149.79 s | 13.95 s | 408 ms |

The [benchmark](testdata/benchmark.py) converts files one at a time. Each total sums per-file times: one Python CLI run, the median of three calls using a single warmed-up Python converter, or the median of five Blood CLI runs. Both CLI times include starting the program. Two JPEGs and one ZIP produced different output on ARM64.

On a 16-core Intel Xeon with ExifTool installed, all 35 outputs matched. The older v0.3.1 run included 98 additional public files. One `.xls` differed by a warning from the original. Median peak memory per CLI conversion was 164 MB for Python and 7 MB for Blood. [See the comparison chart](https://ampcode.com/artifacts/visuals/blood-vs-python-speed-809fa1db-47a3-4db8-abf5-0c0d931a43f9).

## Differences from the original

Damage and guesses:

- Only the parts of a Word or PowerPoint file that show are read. Damage elsewhere, which makes the original fail, goes unnoticed.
- A file is told by its name or its first bytes where they settle it, and by the original's file-type model otherwise. Text that is valid UTF-8 is read as UTF-8. The original sometimes takes such a file for another type or charset.
- The limit on the characters of a PDF counts a document without forms once. The original counts it twice.

Metadata:

- Without `exiftool`, the original shows no metadata of pictures and audio, and the port does. `EXIFTOOL_PATH=` turns it off.

Added formats:

- `.doc`: text boxes, comments, headers and footers are left out, and equations appear as pictures. Encrypted files and files from Word 95 or older fail with an error.
- `.ppt`: charts and other embedded documents are left out. Encrypted files and files from PowerPoint 95 or older are not read.
- OpenDocument: formulas appear as their preview pictures. Encrypted files fail with an error.
- `.tar`: links, devices and sparse files are skipped, as is a compressed file that is damaged.

Plugins:

- Python plugins cannot be loaded. The original's OCR and RTF plugins are compiled in, and `--use-plugins` turns them on.
- There is no PDF renderer. OCR of a scanned page sends the picture embedded in the page instead of a rendering of it. A page without a usable picture gives an error line, and JPEG 2000 and JBIG2 pictures are skipped.

Network:

- HTTPS works with TLS 1.3 only. Blood's TLS is pre-alpha and unaudited, so do not send secrets through it.
- Proxies, cookies and host names outside ASCII are not supported, and requests carry `User-Agent: blood`.
- Downloads and files other than PDF are limited to 256 MiB. A part of a workbook, or all parts of a presentation, may unpack to at most 1 GiB.
- Azure Document Intelligence and Content Understanding were tested against recorded requests, never against the live services. Signing in with a certificate, a username or some kinds of managed identity is not ported. On Windows, signing in through the Azure CLI does not work either.

Documents:

- pdfminer breaks some ties between text boxes by memory address, so the original's text can change from run to run on such pages. The port breaks those ties by the order in which the boxes were created, so its text never changes.
- PDF arrays and dictionaries are read 500 levels deep. The original follows deeper ones until Python's recursion limit stops it with an error, or ignores them.
- File extensions map to MIME types through Python's built-in table; `/etc/mime.types` is not read.
- The original's command prints xlrd's notices about an odd `.xls` file, such as `WARNING *** file size`, ahead of the Markdown. The port leaves them out.
- A sheet of more than 20,000,000 cells, or a workbook whose cells repeat shared strings to more than 512 MiB, fails with `MemoryError`.
- Of 1,360 randomly damaged files, 1,266 gave the original's output or error message, 83 converted where the original fails, and 11 failed with another message. XML in an encoding Blood has no table for, such as VISCII or EUC-TW, counts as unsupported.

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

## Release

Set `markitdown.VERSION`, add a section for it to `CHANGELOG.md`, and push a tag such as `v0.3.0`. `.github/workflows/release.yml` then builds the packages, runs each on its own system, and publishes them if every output matches.

## Licenses

MIT, like the original; see `LICENSE`. `THIRD_PARTY_NOTICES` covers the libraries that parts of this are translated from, and `pkg/sniff/NOTICE` covers the Magika model that recognizes file types.

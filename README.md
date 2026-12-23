# MarkItDown in Blood

[MarkItDown](https://github.com/microsoft/markitdown) turns files into Markdown. This is a port of version 0.1.10 (commit 3ad018d) from Python to [Blood](https://github.com/anomalyco/blood) 0.0.19. It builds two native programs that need no Python, and aims to print the same Markdown as the original, byte for byte.

It reads PDF, Word, PowerPoint, Excel (`.xlsx` and `.xls`), Outlook messages, EPUB, HTML, Wikipedia, Bing and YouTube pages, RSS and Atom, CSV, Jupyter notebooks, images, audio, ZIP files and plain text.

It also reads formats that the original refuses:

- OpenDocument text, spreadsheets and presentations (`.odt`, `.ods`, `.odp`)
- Word and PowerPoint files from before 2007 (`.doc`, `.ppt`)
- binary Excel workbooks (`.xlsb`)
- `.tar` archives, and anything compressed with gzip, bzip2 or xz
- GIF, WebP, TIFF, BMP, HEIC and AVIF pictures, and FLAC, Ogg, AAC, AIFF and WMA audio

Those are tried only when all of the original's converters have declined or failed, so they change nothing about the documents it can read. The exception is a ZIP file that holds such formats: the original leaves them out, and this port shows them.

## Download

The [latest release](https://github.com/pcstyleorg/bloody-markitdown/releases/latest) has both programs, `markitdown` and `markitdown-mcp`, for four systems:

| System | File | Needs |
|---|---|---|
| Linux | `markitdown-linux-x86_64.tar.gz` | glibc 2.34 or newer, as in Ubuntu 22.04, Debian 12 and RHEL 9 |
| Mac with Apple silicon | `markitdown-macos-arm64.tar.gz` | macOS 15 or newer |
| Mac with an Intel processor | `markitdown-macos-x86_64.tar.gz` | macOS 15 or newer |
| Windows | `markitdown-windows-x86_64.zip` | 64-bit Windows 10 or newer |

The x86_64 programs need a processor with AVX2, such as an Intel Haswell, an AMD Zen or anything newer. The programs are not signed, so macOS blocks them if a browser downloaded them. Allow them with `xattr -d com.apple.quarantine markitdown markitdown-mcp`.

As with the original, audio other than WAV needs `ffmpeg`, and the metadata of pictures and audio needs `exiftool`.

## Build

You need Blood 0.0.19 and Clang 16 or newer.

```sh
blood pkg fetch
blood build markitdown.cli.main -o build/markitdown
blood build markitdown.mcp.main -o build/markitdown-mcp
```

`./release.sh` builds the same two programs with a profile of the files in `testdata`. They take about a fifth less memory and 5 to 15% less time. It also needs `llvm-profdata`, which is part of LLVM.

Blood 0.0.19 has no Windows release, so the Windows programs are built on Linux. `windows-sdk.sh` downloads Microsoft's import libraries for that, which means accepting [their license](https://go.microsoft.com/fwlink/?LinkId=2086102):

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

Median times on a 16-core Linux machine, for 98 public files of ten formats and the 35 files in `testdata/files` that are not audio. The port was built with `./release.sh`:

| | Original | Port | Speedup |
|---|---|---|---|
| Public files | 1,010 ms | 3.0 ms | 343x |
| `testdata/files` | 1,014 ms | 4.5 ms | 223x |
| All 133, one after another | 144.7 s | 1.6 s | 91x |
| The same, with the original already loaded in Python | 13.1 s | 1.6 s | 8.2x |

Most of the difference is the second that Python takes to load the original. The port's times include starting the program, and even so an already loaded original was faster on only 6 of the 133 files. Pictures gain only about 6x, since both programs wait for `exiftool`.

The median peak memory was 164 MB for the original and 7.6 MB for the port. A Word file with 12 MB of XML in it took the original 24 s and 821 MB, and the port 0.5 s and 97 MB.

## Differences from the original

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
- Damaged files give the original's output or its error message, as far as thousands of randomly damaged ones can show. The rest differ in the wording of an error. XML in an encoding Blood has no table for, such as VISCII or EUC-TW, counts as unsupported.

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

Set `markitdown.VERSION`, add a section for it to `CHANGELOG.md`, and push a tag such as `v0.2.0`. `.github/workflows/release.yml` then builds the packages, runs each on its own system, and publishes them if every output matches.

## Licenses

MIT, like the original; see `LICENSE`. `THIRD_PARTY_NOTICES` covers the libraries that parts of this are translated from, and `pkg/sniff/NOTICE` covers the Magika model that recognizes file types.

# MarkItDown in Blood

[MarkItDown](https://github.com/microsoft/markitdown) turns files into Markdown. This is a port of version 0.1.10 (commit 3ad018d) from Python to [Blood](https://github.com/anomalyco/blood) 0.0.19. It builds two native programs that need no Python, and aims to print the same Markdown as the original, byte for byte.

It reads PDF, Word, PowerPoint, Excel (`.xlsx` and `.xls`), Outlook messages, EPUB, HTML, Wikipedia, Bing and YouTube pages, RSS and Atom, CSV, Jupyter notebooks, images, audio, ZIP files and plain text.

## Build

You need Blood 0.0.19 and Clang 16 or newer.

```sh
blood build markitdown.cli.main -o build/markitdown
blood build markitdown.mcp.main -o build/markitdown-mcp
```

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

Median times on a 16-core Linux machine, for 98 public files of ten formats and the 35 files in `testdata/files` that are not audio:

| | Original | Port | Speedup |
|---|---|---|---|
| Public files | 927 ms | 13 ms | 70x |
| `testdata/files` | 1,053 ms | 17 ms | 61x |
| All 133, one after another | 135.8 s | 3.3 s | 41x |
| The same, with the original already loaded in Python | 12.3 s | 3.3 s | 3.7x |

Most of the difference is the second that Python takes to load the original. The port's times include starting the program, so on 72 of the 133 files an already loaded original was faster. Pictures gain only about 5.5x, since both programs wait for `exiftool`. On small files the original takes about 168 MB of memory and the port 8 to 14 MB.

## Differences from the original

Plugins:

- Python plugins cannot be loaded. The original's OCR and RTF plugins are compiled in, and `--use-plugins` turns them on.
- There is no PDF renderer. OCR of a scanned page sends the picture embedded in the page instead of a rendering of it. A page without a usable picture gives an error line, and JPEG 2000 and JBIG2 pictures are skipped.

Network:

- HTTPS works with TLS 1.3 only. Blood's TLS is pre-alpha and unaudited, so do not send secrets through it.
- Proxies, cookies and host names outside ASCII are not supported, and requests carry `User-Agent: blood`.
- Downloads and files other than PDF are limited to 256 MiB. A part of a workbook, or all parts of a presentation, may unpack to at most 1 GiB.
- Azure Document Intelligence and Content Understanding were tested against recorded requests, never against the live services. Signing in with a certificate, a username or some kinds of managed identity is not ported.

Documents:

- pdfminer breaks some ties between text boxes by memory address, so the original's text can change from run to run on such pages. The port breaks those ties by the order in which the boxes were created, so its text never changes.
- PDF arrays and dictionaries are read 500 levels deep. The original follows deeper ones until Python's recursion limit stops it with an error, or ignores them.
- File extensions map to MIME types through Python's built-in table; `/etc/mime.types` is not read.
- The original's command prints xlrd's notices about an odd `.xls` file, such as `WARNING *** file size`, ahead of the Markdown. The port leaves them out.
- A sheet of more than 20,000,000 cells, or a workbook whose cells repeat shared strings to more than 512 MiB, fails with `MemoryError`.
- Damaged files give the original's output or its error message, as far as thousands of randomly damaged ones can show. The rest differ in the wording of an error. XML in an encoding Blood has no table for, such as VISCII or EUC-TW, counts as unsupported.

## Test

```sh
blood test
testdata/compare.sh
```

`compare.sh` converts every file in `testdata/files` with the built program and compares the result with what the original printed. `testdata/generate.py` writes those expected files.

## Licenses

MIT, like the original; see `LICENSE`. `THIRD_PARTY_NOTICES` covers the libraries that parts of this are translated from, and `pkg/sniff/NOTICE` covers the Magika model that recognizes file types.

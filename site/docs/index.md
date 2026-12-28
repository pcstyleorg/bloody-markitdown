---
title: Quickstart
---

[Download the archive](https://bloody-markitdown.vercel.app/) for your computer and extract it. Open a terminal in the extracted directory. See [Installation](/install) for system requirements and macOS permissions.

## Convert a file

Put `report.pdf` beside the program. This command saves the Markdown in `report.md`:

```sh
./markitdown report.pdf -o report.md
```

Omit `-o` to print the result. Use `-x` to tell the converter which format to expect on standard input:

```sh
./markitdown -x csv < table.csv
./markitdown --help
```

## Convert a web page

```sh
./markitdown https://example.com/
```

Use public URLs only. Blood’s TLS implementation is unaudited. Do not send secrets through it.

## Connect an MCP client

Set the client’s server command to the absolute path of `markitdown-mcp` (`markitdown-mcp.exe` on Windows). The server communicates over standard input and output by default. Run `./markitdown-mcp --http` for HTTP instead.

## Use the Blood package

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

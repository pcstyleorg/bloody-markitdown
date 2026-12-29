# Bloody MarkItDown

[![BloodPkg](https://bloodpkg.org/badge/pcstyleorg/bloody-markitdown.svg)](https://bloodpkg.org/pkg/pcstyleorg/bloody-markitdown/)

Convert PDFs, Office documents, web pages and archives to Markdown with a native CLI and MCP server. No Python required. This is a [Blood](https://github.com/anomalyco/blood) port of [Microsoft MarkItDown](https://github.com/microsoft/markitdown) 0.1.10 plus [the DOCX equation fix](https://github.com/microsoft/markitdown/commit/3ad018d).

[Download](https://bloody-markitdown.vercel.app/) · [Quickstart](https://bloody-markitdown.vercel.app/docs) · [Formats and differences](https://bloody-markitdown.vercel.app/docs/formats) · [Build and test](https://bloody-markitdown.vercel.app/docs/development)

Blood’s TLS implementation is unaudited. Do not send secrets over HTTPS with these tools.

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

## Licenses

MIT, like the original; see `LICENSE`. `THIRD_PARTY_NOTICES` covers the libraries that parts of this are translated from, and `pkg/sniff/NOTICE` covers the Magika model that recognizes file types.

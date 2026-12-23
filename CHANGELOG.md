# Changelog

## 0.2.0

New formats, all of which the original refuses:

- OpenDocument text, spreadsheets and presentations (`.odt`, `.ods`, `.odp`)
- Word and PowerPoint files from before 2007 (`.doc`, `.ppt`)
- binary Excel workbooks (`.xlsb`)
- `.tar` archives, and anything compressed with gzip, bzip2 or xz
- GIF, WebP, TIFF, BMP, HEIC and AVIF pictures, and FLAC, Ogg, AAC, AIFF and WMA audio

They are tried only after all of the original's converters, and not inside ZIP files, so the output for files that the original reads stays the same.

Fixed:

- A crafted ZIP file, an RTF file with a character outside ASCII right after `\pict`, and some answers from Azure stopped the program instead of giving the original's output or error.
- Files with very many footnotes, very long numbered lists, or a number format full of brackets took minutes.

Also:

- Programs for Macs with an Intel processor.
- `--version` prints this port's own version. It still follows version 0.1.10 of the original.
- Functions throughout the code have contracts, which let the compiler prove more of its safety checks.

## 0.1.10

The first release: the original's converters, command and MCP server, for Linux, macOS and Windows. The Intel Mac programs were added to it later the same day.

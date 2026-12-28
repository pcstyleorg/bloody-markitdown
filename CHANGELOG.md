# Changelog

## 0.3.3

- Both Linux downloads now work with glibc 2.24 and newer, down from 2.34. Release checks convert a Word document through both programs in the AWS Lambda Node.js 18 image on x86_64 and ARM64.
- The optional Azure CLI login method requires glibc 2.29 or newer.

## 0.3.2

- Programs for Linux on ARM, such as AWS Graviton machines. They convert as the others do.

## 0.3.1

Faster, mostly for large files:

- Large Word documents are read on several threads. One with 12 MB of XML takes 57 ms instead of 109, and 42 MB of memory instead of 60.
- Workbooks with thousands of unnamed or repeated columns take half the time.
- On Linux, large blocks of memory use huge pages. A workbook that makes 100 MB of Markdown takes a quarter less time.
- PDF pages with much drawing take up to a quarter less processor time.

## 0.3.0

About four times faster than 0.2.0 on the 133 benchmark files, and about 340 times faster than the original.

Faster:

- PDF pages, slides, large sheets, and the members of ZIP and tar files are shared among up to eight threads.
- Word, Excel, PowerPoint and HTML files are read straight from their bytes, and only the parts that show.
- The metadata of pictures and audio is read without starting `exiftool`, which took most of the time for them. An `exiftool` named by the option or by `EXIFTOOL_PATH` is still used for every file, and one on `PATH` only for files that hold something unknown.
- Most files without a known name are told by their first bytes instead of the file-type model.

Changed:

- ZIP files show their members in the formats that only this port reads.
- Pictures and audio show their metadata without `exiftool` installed. `EXIFTOOL_PATH=` turns it off.
- Damage in a part of a Word or PowerPoint file that does not show no longer stops the conversion.
- Some UTF-8 files that were read in another charset, or refused, now convert properly.
- The limit on the characters of a PDF counts a document without forms once instead of twice.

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

The first release: the original's converters, command and MCP server, for Linux, macOS and Windows.

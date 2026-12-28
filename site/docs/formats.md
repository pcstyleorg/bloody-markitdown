---
title: Formats and limits
---

Bloody MarkItDown reads PDF, Word, PowerPoint, Excel (`.xlsx` and `.xls`), Outlook messages, EPUB, HTML, Wikipedia, Bing and YouTube pages, RSS and Atom, CSV, Jupyter notebooks, images, audio, ZIP files and plain text.

It also reads formats that the original refuses:

- OpenDocument text, spreadsheets and presentations (`.odt`, `.ods`, `.odp`)
- Word and PowerPoint files from before 2007 (`.doc`, `.ppt`)
- binary Excel workbooks (`.xlsb`)
- `.tar` archives, and anything compressed with gzip, bzip2 or xz
- GIF, WebP, TIFF, BMP, HEIC and AVIF pictures, and FLAC, Ogg, AAC, AIFF and WMA audio

Inside a ZIP file, the original leaves such formats out, and this port shows them.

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

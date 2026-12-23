"""Writes fonts.pdf, one font of each kind, and fonts.txt, what pdfminer.six makes of them.

Run with the original's interpreter: `python generate_fonts.py`.
"""

import os
import struct

from pdfminer.pdfdocument import PDFDocument
from pdfminer.pdffont import PDFUnicodeNotDefined
from pdfminer.pdfinterp import PDFResourceManager
from pdfminer.pdfparser import PDFParser

HERE = os.path.dirname(os.path.abspath(__file__))


def stream(extra, data):
    if isinstance(data, str):
        data = data.encode("latin-1")
    return f"<< /Length {len(data)} {extra} >>\nstream\n".encode() + data + b"\nendstream"


def truetype():
    """Only a `cmap` table: `A` to `C` as glyphs 1 to 3, and a space and a no-break space as 4."""
    ends, starts, deltas = (0x20, 0x43, 0xA0, 0xFFFF), (0x20, 0x41, 0xA0, 0xFFFF), (-28, -64, -156, 1)
    table = struct.pack(">HHHHHHH", 4, 48, 0, 8, 8, 2, 0)
    table += struct.pack(">4HH4H4h4H", *ends, 0, *starts, *deltas, 0, 0, 0, 0)
    cmap = struct.pack(">HHHHL", 0, 1, 3, 1, 12) + table
    return b"\0\1\0\0" + struct.pack(">HHHH", 1, 16, 0, 0) + struct.pack(">4sLLL", b"cmap", 0, 28, len(cmap)) + cmap


TYPE1 = """%!PS-AdobeFont-1.0: Tiny
/Encoding 256 array
0 1 255 {1 index exch /.notdef put} for
dup 65 /B put
dup 66 /f_i put
dup 67 /uni20AC put
readonly def
"""
TO_UNICODE = """/CIDInit /ProcSet findresource begin
begincmap
1 begincodespacerange <0000> <FFFF> endcodespacerange
2 beginbfchar
<0001> <00660069>
<0002> <D835DC00>
endbfchar
3 beginbfrange
<0003> <0005> <0061>
<0006> <0007> [<0058> <0059005A>]
<0008> <0008> <0020>
endbfrange
1 beginbfchar <0008> <00A0> endbfchar
endcmap
"""

# A font dictionary, and the string to show with it.
FONTS = [
    ("/Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding", "Wi \x80\xe9\x00"),
    ("/Subtype /TrueType /BaseFont /TimesNewRoman,Bold", "A\x80\x95"),
    ("/Subtype /Type1 /BaseFont /Courier-Oblique /Encoding /MacRomanEncoding", "A\x8a"),
    ("/Subtype /Type1 /BaseFont /Symbol", "aA"),
    ("/Subtype /Type1 /BaseFont /AAAAAA+Tiny /FirstChar 65 /Widths [600 610.5] /FontDescriptor 20 0 R", "ABCD"),
    (
        "/Subtype /TrueType /BaseFont /Sub /FirstChar 1 /Widths [500 21 0 R /None 400] /ToUnicode 22 0 R "
        "/FontDescriptor << /FontName /Sub /Ascent 905 /Descent 212 /MissingWidth 7 >> "
        "/Encoding << /BaseEncoding /MacRomanEncoding /Differences [1 /A 9 /Euro /g12 /uni00410042 /A.alt] >>",
        "\x01\x02\x03\x04\x09\x0a\x0b\x0c\x41",
    ),
    (
        "/Subtype /Type3 /FirstChar 97 /Widths [8 9] /FontBBox [0 -2 10 11] /FontMatrix [0.1 0 0 0.2 0 0] "
        "/Encoding << /Differences [97 /a /b] >>",
        "abc",
    ),
    (
        "/Subtype /Type0 /BaseFont /Cid /Encoding /Identity-H /ToUnicode 22 0 R /DescendantFonts [<< "
        "/Subtype /CIDFontType2 /CIDSystemInfo << /Registry (Adobe) /Ordering (Identity) >> /DW 750 "
        "/W [1 [501 502.5] 4 6 21 0 R] /FontDescriptor << /FontName /Cid /Ascent 800 /Descent -200 >> >>]",
        "\0\x01\0\x02\0\x03\0\x05\0\x06\0\x07\0\x08\0\x09\0",
    ),
    (
        "/Subtype /Type0 /BaseFont /Cid /Encoding /Identity-H /DescendantFonts [<< /Subtype /CIDFontType2 "
        "/CIDSystemInfo << /Registry (Adobe) /Ordering (Identity) >> /FontDescriptor << /FontFile2 23 0 R >> >>]",
        "\0\x01\0\x03\0\x04\0\x09",
    ),
    (
        "/Subtype /Type0 /BaseFont /Mincho /Encoding /90ms-RKSJ-H /DescendantFonts [<< /Subtype /CIDFontType0 "
        "/CIDSystemInfo << /Registry (Adobe) /Ordering (Japan1) >> /W [231 325 500] >>]",
        "A\x93\xfa\x96{\xfd\xb1\x81",
    ),
    (
        "/Subtype /Type0 /BaseFont /Song /Encoding 24 0 R /DescendantFonts [<< /Subtype /CIDFontType0 "
        "/CIDSystemInfo << /Registry (Adobe) /Ordering (GB1) >> "
        "/DW2 [800 -900] /W2 [4559 [-700 300 750] 34 34 -400 250 850] >>]",
        "A\xe4\xb8\xad\xe3\x80\x81\xff",
    ),
    (
        "/Subtype /Type0 /BaseFont /Gulim /Encoding /KSCms-UHC-V /DescendantFonts [<< /Subtype /CIDFontType0 "
        "/CIDSystemInfo << /Registry (Adobe) /Ordering (Korea1) >> >>]",
        "\xc7\xd1\xa1\xa2",
    ),
    (
        "/Subtype /Type0 /BaseFont /Unknown /Encoding /NoSuch-H /DescendantFonts [<< /Subtype /CIDFontType0 "
        "/CIDSystemInfo << /Registry (Adobe) /Ordering (Japan1) >> >>]",
        "abc",
    ),
    ("/Subtype /Type3 /FontBBox [0 0 1 1]", "a"),
    ("/Subtype /Type1 /BaseFont /NoLength /FontDescriptor << /FontFile 22 0 R >>", "a"),
    ("/Subtype /Type0 /BaseFont /Bad", "a"),
    # A default width that is not a number is an error only for a character that needs it.
    (
        "/Subtype /Type0 /BaseFont /BadWidth /Encoding /Identity-H /DescendantFonts [<< /Subtype /CIDFontType2 "
        "/CIDSystemInfo << /Registry (Adobe) /Ordering (Identity) >> /DW /None /W [1 [501]] >>]",
        "\0\x01\0\x02",
    ),
]

objects = {
    1: b"<< /Type /Catalog /Pages 2 0 R >>",
    2: b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
    3: b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 9 9] >>",
    20: b"<< /FontName /AAAAAA+Tiny /Ascent 700 /Descent -150.5 /MissingWidth 333 /FontFile 25 0 R >>",
    21: b"555",
    22: stream("", TO_UNICODE),
    23: stream("", truetype()),
    24: stream("/Type /CMap /CMapName /UniGB-UTF8-V", "1 begincidrange <00> <FF> 0 endcidrange"),
    25: stream(f"/Length1 {len(TYPE1)}", TYPE1),
}
for i, (font, _) in enumerate(FONTS):
    objects[30 + i] = f"<< /Type /Font {font} >>".encode()

pdf, offsets = b"%PDF-1.7\n", {}
for num, body in objects.items():
    offsets[num] = len(pdf)
    pdf += b"%d 0 obj\n" % num + body + b"\nendobj\n"
start = len(pdf)
pdf += b"xref\n0 %d\n" % (max(objects) + 1)
for num in range(max(objects) + 1):
    pdf += b"%010d %05d %s \n" % ((offsets[num], 0, b"n") if num in offsets else (0, 65535, b"f"))
pdf += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (max(objects) + 1, start)
path = os.path.join(HERE, "fonts.pdf")
with open(path, "wb") as f:
    f.write(pdf)

lines = []
with open(path, "rb") as f:
    doc = PDFDocument(PDFParser(f))
    for i, (_, text) in enumerate(FONTS):
        shown = text.encode("latin-1")
        lines.append(f"font {30 + i} {shown.hex()}")
        try:
            font = PDFResourceManager().get_font(None, doc.getobj(30 + i))
        except Exception as e:
            lines.append(type(e).__name__)
            continue
        kind = ("vertical " if font.is_vertical() else "") + ("multibyte " if font.is_multibyte() else "")
        lines.append(f"{font.fontname} {kind}{font.get_ascent() + 0.0!r} {font.get_descent() + 0.0!r}")
        for cid in font.decode(shown):
            try:
                text = "".join(f"+{ord(c):04x}" for c in font.to_unichr(cid))
            except PDFUnicodeNotDefined:
                text = "-"
            try:
                line = f"{cid} {text} {font.char_width(cid) + 0.0!r}"
            except TypeError as e:
                line = f"{cid} {text} {e}"
            if font.is_vertical():
                x, y = font.char_disp(cid)
                line += f" {x and float(x)} {float(y)!r}"
            lines.append(line)
with open(os.path.join(HERE, "fonts.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")

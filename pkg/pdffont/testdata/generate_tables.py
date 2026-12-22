"""Writes ../tables.blood from pdfminer.six's glyph list, encodings and font metrics.

Run with the original's interpreter: `python generate_tables.py`.
"""

import os

from pdfminer.encodingdb import EncodingDB
from pdfminer.fontmetrics import FONT_METRICS
from pdfminer.glyphlist import glyphname2unicode

HERE = os.path.dirname(os.path.abspath(__file__))


def wrap(words, sep, indent, width=116):
    lines, line = [], ""
    for w in words:
        if line and len(indent) + len(line) + len(sep) + len(w) > width:
            lines.append(indent + line)
            line = w
        else:
            line = line + sep + w if line else w
    lines.append(indent + line)
    return lines


def array(doc, name, values, out):
    out.append("")
    if doc:
        out.append(f"/// {doc}")
    out.append(f"priv const {name}: [u16; {len(values)}] = [")
    lines = wrap([str(v) for v in values], ", ", "    ")
    out.extend(line + "," for line in lines[:-1])
    out.append(lines[-1])
    out.append("]")


out = [
    "// Written by testdata/generate_tables.py from pdfminer.six. Do not edit.",
    "namespace markitdown.pdffont",
    "",
    "/// The Adobe Glyph List as `name=hex` entries, `+` between the characters of one glyph. The",
    "/// entries are in byte order and one space or newline apart, so `glyph_text` can bisect them.",
    'priv const GLYPH_LIST: str = """',
]
out += wrap(
    [n + "=" + "+".join(f"{ord(c):x}" for c in t) for n, t in sorted(glyphname2unicode.items())],
    " ",
    "",
)
out.append('"""')

for name, const in [
    ("StandardEncoding", "STANDARD_ENCODING"),
    ("MacRomanEncoding", "MAC_ROMAN_ENCODING"),
    ("WinAnsiEncoding", "WIN_ANSI_ENCODING"),
    ("PDFDocEncoding", "PDF_DOC_ENCODING"),
]:
    table = EncodingDB.encodings[name]
    assert all(len(t) == 1 and 0 < ord(t) < 0x10000 for t in table.values())
    array(f"`{name}`: the character of each code, 0 where there is none.", const, [ord(table.get(i, "\0")) for i in range(256)], out)

latin = sorted(FONT_METRICS["Helvetica"][1])
array("The characters the twelve Latin standard fonts have a width for, sorted.", "LATIN_CHARS", [ord(c) for c in latin], out)
for name, const in [
    ("Helvetica", "HELVETICA"),
    ("Helvetica-Bold", "HELVETICA_BOLD"),
    ("Times-Roman", "TIMES_ROMAN"),
    ("Times-Bold", "TIMES_BOLD"),
    ("Times-Italic", "TIMES_ITALIC"),
    ("Times-BoldItalic", "TIMES_BOLD_ITALIC"),
]:
    widths = FONT_METRICS[name][1]
    assert sorted(widths) == latin
    array("", const + "_WIDTHS", [widths[c] for c in latin], out)
for name in ("Symbol", "ZapfDingbats"):
    widths = FONT_METRICS[name][1]
    const = {"Symbol": "SYMBOL", "ZapfDingbats": "DINGBATS"}[name]
    array("", const + "_CHARS", [ord(c) for c in sorted(widths)], out)
    array("", const + "_WIDTHS", [widths[c] for c in sorted(widths)], out)
assert all(FONT_METRICS[n][1] == dict.fromkeys(latin, 600) for n in FONT_METRICS if n.startswith("Courier"))
assert FONT_METRICS["Helvetica-Oblique"][1] == FONT_METRICS["Helvetica"][1]
assert FONT_METRICS["Helvetica-BoldOblique"][1] == FONT_METRICS["Helvetica-Bold"][1]

with open(os.path.join(HERE, "..", "tables.blood"), "w", encoding="ascii") as f:
    f.write("\n".join(out) + "\n")

"""Writes ../printable.blood: what `str.isprintable` refuses above ASCII, which `repr()` escapes.

Run with the original's interpreter: `python generate_printable.py`.
"""

import pathlib
import sys
import unicodedata

r = []
for c in range(0x80, 0x110000):
    if 0xD800 <= c < 0xE000:
        continue
    if not chr(c).isprintable():
        if r and (r[-1][1] == c - 1 or (r[-1][1] == 0xD7FF and c == 0xE000)):
            r[-1][1] = c
        else:
            r.append([c, c])
version = f"Python {sys.version_info[0]}.{sys.version_info[1]} (Unicode {unicodedata.unidata_version})"
out = [
    f"// Written by testdata/generate_printable.py from `str.isprintable` of {version}. Do not edit.",
    "namespace markitdown.pdfdoc",
    "",
    "/// The first and last character of each range above ASCII that Python's `repr()` escapes, in order.",
    f"priv const UNPRINTABLE: [(u32, u32); {len(r)}] = [",
]
line = "   "
for a, b in r:
    item = f" (0x{a:X}, 0x{b:X}),"
    if len(line) + len(item) > 116:
        out.append(line)
        line = "   "
    line += item
out += [line, "]", ""]
pathlib.Path(__file__).parent.with_name("printable.blood").write_text("\n".join(out))

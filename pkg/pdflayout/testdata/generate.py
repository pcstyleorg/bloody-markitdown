"""Writes the `.txt` beside each `.items` in this directory with pdfminer.six 20260107.

    python pkg/pdflayout/testdata/generate.py

An `.items` file holds pages as pdfminer has them before layout analysis, one object per line:

    P x0 y0 x1 y1        a page starts
    C x0 y0 x1 y1 HEX    a character and its text in UTF-8
    F x0 y0 x1 y1        a figure starts; E ends it
    O                    a line, curve or image

`pages.items` comes from PDF files, `synthetic.items` from random boxes chosen for equal
distances, cell borders, blanks, overlaps and boxes off the page.
"""

import io
import pathlib

import pdfminer.layout as layout
from pdfminer.converter import TextConverter
from pdfminer.pdfinterp import PDFResourceManager

ages: dict = {}
# Equal distances between boxes are decided by id(), which differs from run to run. The port
# takes the object made first.
layout.id = lambda obj: ages.setdefault(obj, len(ages))


def pages(lines):
    stack = []
    for line in lines:
        kind, *rest = line.split(" ")
        bbox = tuple(map(float, rest[:4]))
        if kind == "P":
            if stack:
                yield stack[0]
            stack = [layout.LTPage(1, bbox)]
        elif kind == "C":
            char = layout.LTChar.__new__(layout.LTChar)
            char._text = bytes.fromhex(rest[4]).decode()
            char.set_bbox(bbox)
            stack[-1].add(char)
        elif kind == "F":
            figure = layout.LTFigure("", (0, 0, 1, 1), (1, 0, 0, 1, 0, 0))
            figure.set_bbox(bbox)
            stack[-1].add(figure)
            stack.append(figure)
        elif kind == "E":
            stack.pop()
        elif kind == "O":
            stack[-1].add(layout.LTCurve(1, [(0, 0), (1, 1)]))
    yield stack[0]


for path in sorted(pathlib.Path(__file__).parent.glob("*.items")):
    out = io.StringIO()
    device = TextConverter(PDFResourceManager(), out)
    for page in pages(path.read_text().splitlines()):
        ages.clear()
        page.analyze(layout.LAParams())
        device.receive_layout(page)
    path.with_suffix(".txt").write_text(out.getvalue(), "utf-8", newline="")

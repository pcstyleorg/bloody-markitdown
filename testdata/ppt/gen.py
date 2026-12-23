"""Writes the .ppt files of this directory, and what the original gives for the same decks as .pptx.

Usage: python gen.py  (needs markitdown[pptx], olefile, and LibreOffice as `soffice`)

LibreOffice writes a thumbnail of 600 KB and drops the alternative text of pictures. So only the
streams that hold the presentation are copied to a new compound file, and the alternative text is added by a
second save at the end of the stream, which is how PowerPoint saves a change.
"""
import copy
import io
import os
import struct
import subprocess
import tempfile
import zlib

import olefile
from markitdown import MarkItDown
from pptx import Presentation
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.util import Inches

HERE = os.path.dirname(os.path.abspath(__file__))
DOCUMENT = "PowerPoint Document"


def png():
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    rows = zlib.compress(b"\0\xff\0\0\0\xff\0" * 2)
    head = struct.pack(">IIBBBBB", 2, 2, 8, 2, 0, 0, 0)
    return io.BytesIO(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(b"IDAT", rows) + chunk(b"IEND", b""))


def new_deck():
    """A presentation with two layouts: each one becomes a master of 5 KB."""
    p = Presentation()
    layouts = p.slide_master.slide_layouts
    for layout in list(layouts):
        if layout.name not in ("Title Only", "Title and Content"):
            layouts.remove(layout)
    return p, {layout.name: layout for layout in layouts}


def add_box(shapes, text, left, top):
    shapes.add_textbox(Inches(left), Inches(top), Inches(2), Inches(0.5)).text_frame.text = text


def shapes_deck():
    p, layouts = new_deck()
    s = p.slides.add_slide(layouts["Title and Content"])
    s.shapes.title.text = "Quarterly\vreport"
    s.placeholders[1].text = "First point\nSecond point — naïve “quotes”\nΕλληνικά 漢字 😀"
    s.notes_slide.notes_text_frame.text = "Say hello.\nThen begin."

    s = p.slides.add_slide(layouts["Title Only"])
    s.shapes.title.text = "Hidden slide"
    s._element.set("show", "0")
    add_box(s.shapes, "lower", 1, 5)
    add_box(s.shapes, "upper right", 5, 2)
    add_box(s.shapes, "upper left", 1, 2)
    s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(1), Inches(3), Inches(1), Inches(1))
    s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(1), Inches(4), Inches(3), Inches(4))
    group = s.shapes.add_group_shape()
    add_box(group.shapes, "group second", 4, 6.2)
    add_box(group.shapes, "group first", 4, 5.6)
    picture = s.shapes.add_picture(png(), Inches(7), Inches(6.5), Inches(0.5), Inches(0.5))
    picture._element._nvXxPr.cNvPr.set("descr", "Two [red] pixels")

    s = p.slides.add_slide(layouts["Title Only"])
    s.shapes.title.text = "Table"
    table = s.shapes.add_table(3, 3, Inches(1), Inches(2), Inches(6), Inches(2)).table
    for r in range(3):
        for c in range(3):
            table.cell(r, c).text = f"r{r} c{c}"
    table.cell(0, 0).text = "a_b *c*"
    table.cell(1, 1).text = "two\nlines"
    table.cell(2, 2).text = ""
    table.cell(2, 0).merge(table.cell(2, 1))
    return p


def footers_deck():
    """Slides with a footer and a number, one of them without a title."""
    p, layouts = new_deck()
    for title in ("With a footer", ""):
        s = p.slides.add_slide(layouts["Title Only"])
        s.shapes.title.text = title
        for ph in layouts["Title Only"].placeholders:
            if ph.placeholder_format.type in (13, 15):
                e = copy.deepcopy(ph._element)
                s.shapes._spTree.append(e)
                if ph.placeholder_format.type == 15:
                    s.shapes[-1].text_frame.text = "Confidential"
                else:
                    for t in e.iter("{http://schemas.openxmlformats.org/drawingml/2006/main}t"):
                        t.text = str(len(p.slides))
    return p


def record(kind, body, instance=0, version=0):
    return struct.pack("<HHI", instance << 4 | version, kind, len(body)) + body


def describe_picture(streams, text):
    """Saves the slide that has a picture again, with alternative text for the picture."""
    d, user = streams[DOCUMENT], streams["Current User"]
    edit = struct.unpack_from("<I", user, 16)[0]
    directory = struct.unpack_from("<I", d, edit + 20)[0]
    first = struct.unpack_from("<I", d, directory + 8)[0]
    offsets = struct.unpack_from(f"<{first >> 20}I", d, directory + 12)
    # Each container on the way to the picture: slide, drawing, drawing container, group, shape.
    for i, at in enumerate(offsets):
        if struct.unpack_from("<H", d, at + 2)[0] != 0x3EE:
            continue
        body = d[at : at + 8 + struct.unpack_from("<I", d, at + 4)[0]]
        found = add_description(body, text)
        if found == body:
            continue
        at = len(d)
        d += found
        new_directory = len(d)
        d += record(0x1772, struct.pack("<II", 1 << 20 | (first & 0xFFFFF) + i, at))
        new_edit = len(d)
        old = bytearray(d[edit : edit + 36])
        struct.pack_into("<II", old, 16, edit, new_directory)
        d += old
        streams[DOCUMENT] = d
        streams["Current User"] = user[:16] + struct.pack("<I", new_edit) + user[20:]


def add_description(r, text):
    """The record `r` with a description for each picture in it."""
    head, kind, _ = struct.unpack_from("<HHI", r)
    if head & 15 != 15:
        return r
    parts = []
    at = 8
    while at < len(r):
        end = at + 8 + struct.unpack_from("<I", r, at + 4)[0]
        parts.append(add_description(r[at:end], text))
        at = end
    if kind == 0xF004 and struct.unpack_from("<HH", parts[0]) == (75 << 4 | 2, 0xF00A):
        words = (text + "\0").encode("utf-16-le")
        parts.append(record(0xF122, struct.pack("<HI", 0x8000 | 0x4000 | 0x381, len(words)) + words, 1, 3))
    return record(kind, b"".join(parts), head >> 4, 15)


def compound_file(streams):
    """A compound file with these streams in its root. Those under 4096 bytes are padded with zeros."""
    names = sorted(streams, key=lambda n: (len(n), n.upper()))
    sectors, fat, entries = [], [], []

    def add(data):
        start = len(sectors)
        for at in range(0, len(data), 512):
            sectors.append(data[at : at + 512].ljust(512, b"\0"))
            fat.append(len(sectors))
        fat[-1] = 0xFFFFFFFE
        return start

    def entry(name, kind, right, child, start, size):
        raw = (name + "\0").encode("utf-16-le")
        return raw.ljust(64, b"\0") + struct.pack("<HBBIII", len(raw), kind, 1, 0xFFFFFFFF, right, child) + bytes(36) + struct.pack("<IQ", start, size)

    entries.append(entry("Root Entry", 5, 0xFFFFFFFF, 1, 0xFFFFFFFE, 0))
    for i, name in enumerate(names):
        data = streams[name].ljust(4096, b"\0")
        entries.append(entry(name, 2, i + 2 if i + 1 < len(names) else 0xFFFFFFFF, 0xFFFFFFFF, add(data), len(data)))
    directory = add(b"".join(entries).ljust(512, b"\0"))
    count = 1
    while count * 128 < len(sectors) + count:
        count += 1
    first = len(sectors)
    fat += [0xFFFFFFFD] * count
    fat += [0xFFFFFFFF] * (count * 128 - len(fat))
    head = b"\xD0\xCF\x11\xE0\xA1\xB1\x1A\xE1" + bytes(16) + struct.pack("<HHHHH", 0x3E, 3, 0xFFFE, 9, 6) + bytes(6)
    head += struct.pack("<IIIIIIIII", 0, count, directory, 0, 4096, 0xFFFFFFFE, 0, 0xFFFFFFFE, 0)
    head += struct.pack("<109I", *[first + i if i < count else 0xFFFFFFFF for i in range(109)])
    return head + b"".join(sectors) + struct.pack(f"<{len(fat)}I", *fat)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        for name, deck in (("shapes", shapes_deck()), ("footers", footers_deck())):
            source = os.path.join(tmp, name + ".pptx")
            deck.save(source)
            with open(os.path.join(HERE, name + ".ppt.md"), "w", encoding="utf-8") as f:
                f.write(MarkItDown().convert(source).markdown)
            subprocess.run(["soffice", f"-env:UserInstallation=file://{tmp}/profile", "--headless", "--convert-to", "ppt", "--outdir", tmp, source], check=True)
            with olefile.OleFileIO(os.path.join(tmp, name + ".ppt")) as o:
                streams = {n: o.openstream(n).read() for n in (DOCUMENT, "Current User", "Pictures") if o.get_size(n)}
            if name == "shapes":
                describe_picture(streams, "Two [red] pixels")
            with open(os.path.join(HERE, name + ".ppt"), "wb") as f:
                f.write(compound_file(streams))
    # What PowerPoint 95 leaves: a stream called Header, and a Current User stream with only a name.
    with open(os.path.join(HERE, "version95.ppt"), "wb") as f:
        f.write(compound_file({"Header": b"\x0f", "Current User": b"\x04\0\0\0User", DOCUMENT: b"\x03"}))


if __name__ == "__main__":
    main()

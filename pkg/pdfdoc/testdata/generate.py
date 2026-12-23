"""Writes the PDF files of this directory, and beside each what pdfminer.six 20260107 reads from it.

    python generate.py

The encrypted files need pikepdf. They hold random salts, so they are only made when missing.
"""

import hashlib
import io
import logging
import os
import zlib

from pdfminer.pdfdocument import PDFDocument
from pdfminer.pdfpage import PDFPage
from pdfminer.pdfparser import PDFParser
from pdfminer.pdftypes import PDFObjRef, PDFStream, resolve1
from pdfminer.psparser import PSKeyword, PSLiteral

HERE = os.path.dirname(os.path.abspath(__file__))
logging.disable(logging.CRITICAL)

# What pdfminer reads, in the format of `dump` in `files_tests.blood`.

original_init = PDFStream.__init__


def init(self, attrs, rawdata, decipher=None):
    original_init(self, attrs, rawdata, decipher)
    self.rawlen = len(rawdata)


PDFStream.__init__ = init


def show(o):
    if isinstance(o, (PSKeyword, PSLiteral)):
        return "/" + repr(o.name)
    if isinstance(o, (list, tuple)):
        return "[" + ", ".join(map(show, o)) + "]"
    if isinstance(o, dict):
        return "{" + ", ".join(f"{show(k)}: {show(v)}" for k, v in o.items()) + "}"
    if isinstance(o, PDFStream):
        return f"<PDFStream({o.objid!r}): raw={o.rawlen}, {show(o.attrs)}>"
    if isinstance(o, PDFObjRef):
        return f"<PDFObjRef:{o.objid}>"
    return repr(o)


def error(e):
    return f"{type(e).__name__}: {e}"


def content(stream):
    data = stream.get_data()
    return repr(data) if len(data) <= 80 else f"{len(data)} {hashlib.sha256(data).hexdigest()}"


def dump(data):
    try:
        doc = PDFDocument(PDFParser(io.BytesIO(data)))
    except Exception as e:
        return f"open failed {error(e)}\n"
    out = ["catalog " + show(doc.catalog)]
    out += ["info " + show(i) for i in doc.info]
    for n in sorted({n for x in doc.xrefs for n in x.get_objids()}):
        try:
            o = resolve1(PDFObjRef(doc, n))
        except Exception as e:
            out.append(f"{n} failed {error(e)}")
            continue
        out.append(f"{n} {show(o)}")
        if isinstance(o, PDFStream):
            try:
                out.append("  " + content(o))
            except Exception as e:
                out.append("  failed " + error(e))
    try:
        for p in list(PDFPage.create_pages(doc)):
            out.append(f"page {p.pageid} {show([*p.mediabox, *p.cropbox])} {p.rotate} {show(resolve1(p.resources))}")
    except Exception as e:
        out.append("pages failed " + error(e))
    return "\n".join(out) + "\n"


# Building files.


def stream(data, more=b"", length=None):
    n = b"%d" % len(data) if length is None else length
    return b"<</Length " + n + more + b">>\nstream\n" + data + b"\nendstream"


class File:
    def __init__(self, version=b"1.5"):
        self.data = b"%PDF-" + version + b"\n"
        self.places = {}

    def add(self, num, body):
        self.places[num] = len(self.data)
        self.data += b"%d 0 obj\n" % num + body + b"\nendobj\n"

    def table(self, rows, trailer):
        """A classic table. `rows` are (first number, [offset, or None when free])."""
        at = len(self.data)
        self.data += b"xref\n"
        for first, offsets in rows:
            self.data += b"%d %d\n" % (first, len(offsets))
            for q in offsets:
                self.data += b"0000000000 65535 f \n" if q is None else b"%010d 00000 n \n" % q
        self.data += b"trailer\n<<" + trailer + b">>\nstartxref\n%d\n%%%%EOF\n" % at
        return at

    def all(self, trailer=b"/Root 1 0 R"):
        n = max(self.places) + 1
        return self.table([(0, [self.places.get(i) for i in range(n)])], trailer + b"/Size %d" % n)

    def end(self, start):
        """The file, with a last `startxref` for the case that no table wrote it."""
        return self.data + b"startxref\n%d\n%%%%EOF\n" % start


def png_up(data, columns):
    rows = [data[i : i + columns] for i in range(0, len(data), columns)]
    above, out = bytes(columns), b""
    for row in rows:
        out += b"\2" + bytes((a - b) & 255 for a, b in zip(row, above))
        above = row
    return out


def object_stream(objects, more=b""):
    """`objects` are (number, body)."""
    head, body = b"", b""
    for num, text in objects:
        head += b"%d %d " % (num, len(body))
        body += text + b" "
    data = zlib.compress(head + body)
    return stream(data, b"/Type/ObjStm/N %d/First %d/Filter/FlateDecode" % (len(objects), len(head)) + more)


CATALOG = b"<</Type/Catalog/Pages 2 0 R>>"
PAGES = b"<</Type/Pages/Kids[3 0 R]/Count 1>>"
# Object 99 does not exist.
PAGES_AND_GAP = b"<</Type/Pages/Kids[3 0 R 99 0 R]/Count 1>>"
PAGE = b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]/Contents 4 0 R>>"


def table():
    """Two updates: the first replaces an object, the second frees one and adds `/Info`."""
    f = File()
    for num, body in enumerate([CATALOG, PAGES, PAGE, stream(b"old"), b"(kept)", b"[1 -2.50 +3 .5 true null /A#20B (a\\(b\\051\\n) <48 656C6> 5 0 R]"], 1):
        f.add(num, body)
    first = f.all()
    f.add(4, stream(b"new"))
    second = f.table([(4, [f.places[4]])], b"/Root 1 0 R/Size 7/Prev %d" % first)
    f.add(7, b"<</Title(T)/Title(Last wins)/Gone null>>")
    f.table([(5, [None]), (7, [f.places[7]])], b"/Root 1 0 R/Info 7 0 R/Size 8/Prev %d" % second)
    return f.data


def xref_stream(index=None, predictor=True):
    f = File()
    f.add(3, PAGE)
    f.add(4, stream(b"q Q"))
    f.add(5, object_stream([(1, CATALOG), (2, PAGES_AND_GAP), (6, b"<</In(a stream)>>")]))
    at = len(f.data)
    rows = [(0, 0, 255), (2, 5, 0), (2, 5, 1), (1, f.places[3], 0), (1, f.places[4], 0), (1, f.places[5], 0), (2, 5, 2), (1, at, 0)]
    data = b"".join(bytes([a]) + b.to_bytes(2, "big") + bytes([c]) for a, b, c in rows)
    more = b"/Type/XRef/W[1 2 1]/Root 1 0 R/Size 8" + (index or b"") + b"/Filter/FlateDecode"
    if predictor:
        data = png_up(data, 4)
        more += b"/DecodeParms<</Predictor 12/Columns 4>>"
    f.add(7, stream(zlib.compress(data), more))
    return f.end(at)


def hybrid():
    """A classic table whose `/XRefStm` adds the objects of an object stream."""
    f = File()
    for num, body in ((1, CATALOG), (2, PAGES), (3, PAGE), (4, stream(b"q Q")), (5, object_stream([(6, b"(hidden)")]))):
        f.add(num, body)
    at = len(f.data)
    f.add(7, stream(b"\2\0\5\0", b"/Type/XRef/W[1 2 1]/Index[6 1]/Size 8/Root 1 0 R"))
    f.table([(0, [None] + [f.places[i] for i in range(1, 6)] + [None])], b"/Root 1 0 R/Size 8/XRefStm %d" % at)
    return f.data


def damaged(more=()):
    """`startxref` points nowhere, so the whole file is scanned. The last object 4 wins, lengths do
    not count, and object streams add what they hold."""
    f = File()
    for num, body in (
        (1, CATALOG), (2, PAGES), (3, PAGE), (4, stream(b"first")), (4, stream(b"second, with a wrong length", length=b"3")),
        (5, object_stream([(6, b"(packed)"), (8, b"[4 0 R]")])),
        *more,
    ):
        f.add(num, body)
    f.data += b"trailer\n<</Root 1 0 R/Size 10>>\n"
    return f.end(99999)


def lengths():
    f = File()
    data = b"twelve bytes"
    for num, body in enumerate(
        [
            CATALOG, PAGES, PAGE, stream(data), stream(data, length=b"5"), stream(data, length=b"14"), stream(data, length=b"40"),
            stream(data, length=b"99999"), stream(data, length=b"-3"), stream(data, length=b"12 0 R"), stream(data, length=b"(x)"), b"12",
            stream(data).replace(b"stream\ntw", b"stream\r\ntw"), stream(data).replace(b"stream\ntw", b"stream\rtw"),
            stream(data, length=b"99999999999999999999999"),
        ],
        1,
    ):
        f.add(num, body)
    f.all()
    return f.data


def page_tree(more=b""):
    """Inheritance, boxes that are reversed, indirect, missing or not numbers, and odd rotations."""
    f = File()
    for num, body in (
        (1, b"<</Type/Catalog/Pages 2 0 R>>"),
        (2, b"<</Type/Pages/Kids[3 0 R 4 0 R 9 0 R 2 0 R 99 0 R 11 0 R" + more + b"]/MediaBox[0 0 100 200]/Resources<</A 1>>/Rotate 90>>"),
        (3, b"<</Type/Page/Rotate 450>>"),
        (4, b"<</Type/Pages/Kids[5 0 R 6 0 R 7 0 R]/CropBox[10 10 50 50]/Rotate -90>>"),
        (5, b"<</Type/Page/MediaBox[300 400 0 0]/Resources 8 0 R>>"),
        (6, b"<</Type/Page/MediaBox 10 0 R/CropBox[(x) 1 2 3]/Rotate 45>>"),
        (7, b"<</Type/Page/MediaBox[1 2 3]/Rotate/R>>"),
        (8, b"<</Font<</F1 3 0 R>>>>"),
        (9, b"<</type/Page/MediaBox[0 0 1.5 2.5]>>"),
        (10, b"[0 0 12 0 R 9]"),
        (11, b"<</Kids[3 0 R]/Type/Pages>>"),
        (12, b"7.5"),
        (13, b"<</Type/Page/MediaBox[0 0 8 0 R 9]>>"),
    ):
        f.add(num, body)
    f.all()
    return f.data


def odd_values():
    """Keywords where values belong, names and keywords that are not UTF-8, and integers past 64 bits."""
    f = File()
    for num, body in enumerate(
        [
            CATALOG, PAGES, PAGE, stream(b"q"),
            b"[foo \xb3 \xc3\xa9 /\xb3 /\xc2\xad /\xc3\xa9 /b'x]",
            b"[9223372036854775807 9223372036854775808 -0099999999999999999999 +99999999999999999999 99999999999999999999 0 R]",
            b"<</A foo/B null/\xff 1/A \xb3>>",
            b"<</A \xb3 0/B 99999999999999999999>>",
            stream(b"x", b"/Filter 99999999999999999999"),
            stream(b"x", b"/Filter \xb3"),
        ],
        1,
    ):
        f.add(num, body)
    f.all()
    return f.data


def no_page_tree():
    """Without a usable `/Pages`, pdfminer looks at every object."""
    f = File()
    for num, body in ((1, b"<</Type/Catalog/Pages 9 0 R>>"), (2, PAGES), (3, PAGE), (4, stream(b"q")), (5, PAGE.replace(b"612", b"100"))):
        f.add(num, body)
    f.all()
    return f.data


def lzw(data):
    table, bits, width, word = {bytes([i]): i for i in range(256)}, "", 9, b""
    nxt = 258
    bits += format(256, "09b")
    for i in range(len(data)):
        c = data[i : i + 1]
        if word + c in table:
            word += c
            continue
        bits += format(table[word], f"0{width}b")
        table[word + c] = nxt
        nxt += 1
        width = 12 if nxt >= 2048 else 11 if nxt >= 1024 else 10 if nxt >= 512 else 9
        word = c
    bits += format(table[word], f"0{width}b") + format(257, f"0{width}b")
    bits += "0" * (-len(bits) % 8)
    return bytes(int(bits[i : i + 8], 2) for i in range(0, len(bits), 8))


def packed(bits):
    bits = bits.replace(" ", "")
    bits += "0" * (-len(bits) % 8)
    return bytes(int(bits[i : i + 8], 2) for i in range(0, len(bits), 8))


def filters():
    text = b"".join(b"%d squared is %d\n" % (i, i * i) for i in range(300))
    flate = zlib.compress(text)
    raw = zlib.compressobj(wbits=-15)
    raw = raw.compress(text) + raw.flush()
    flipped = bytearray(flate)
    flipped[len(flate) // 2] ^= 0x55
    sample = bytes((i * 7 + i // 5) & 255 for i in range(48))
    rows = b"".join(bytes([kind]) + sample[i * 8 : i * 8 + 8] for i, kind in enumerate((0, 1, 2, 3, 4, 2)))
    fax = b"/Filter/CCITTFaxDecode/DecodeParms<</K -1/Columns 16%s>>"
    # Horizontal 4 white 3 black, three lines of vertical modes, a pass, then the end marker.
    lines = packed("001 1011 10 1  1 1 1  011 010 1  0001 1  000011 000010 1  000000000001 000000000001")
    aligned = b"".join(map(packed, ("001 1011 10 1", "1 1 1", "011 010 1", "0001 1", "000000000001 000000000001")))
    f = File()
    for num, body in enumerate(
        [
            CATALOG, PAGES, PAGE, stream(b"q"),
            stream(flate, b"/Filter/FlateDecode"),
            stream(flate[: len(flate) // 2], b"/Filter/FlateDecode"),
            stream(bytes(flipped), b"/Filter/FlateDecode"),
            stream(flate[:-4] + b"\0\0\0\0", b"/Filter/FlateDecode"),
            stream(flate + b"trailing", b"/Filter/Fl"),
            stream(raw, b"/Filter/FlateDecode"),
            stream(b"not zlib", b"/Filter/FlateDecode"),
            stream(lzw(text), b"/Filter/LZWDecode"),
            stream(lzw(text)[:700], b"/Filter/LZW"),
            stream(b"<~87cURD]i,\"Ebo80~>", b"/Filter/ASCII85Decode"),
            stream(b"87cUR z D]i,\n\"Ebo", b"/Filter/A85"),
            stream(b"48 65 6c 6C\n6f 2>", b"/Filter/ASCIIHexDecode"),
            stream(b"4865zz6c", b"/Filter/AHx"),
            stream(b"\4Hello\xfe!\0?\x80ignored", b"/Filter/RunLengthDecode"),
            stream(b"\x0aHello", b"/Filter/RL"),
            stream(zlib.compress(b"\4Hello\xfe!\x80").hex().encode() + b">", b"/Filter[/AHx/Fl/RL]"),
            stream(zlib.compress(rows), b"/Filter/FlateDecode/DecodeParms<</Predictor 15/Columns 8>>"),
            stream(zlib.compress(rows), b"/Filter/FlateDecode/DecodeParms<</Predictor 10/Columns 4/Colors 2>>"),
            stream(zlib.compress(rows[:40]), b"/Filter/FlateDecode/DecodeParms<</Predictor 15/Columns 8>>"),
            stream(zlib.compress(b"\7" + rows), b"/Filter/FlateDecode/DecodeParms<</Predictor 15/Columns 8>>"),
            stream(zlib.compress(sample), b"/Filter/FlateDecode/DecodeParms[<</Predictor 2/Columns 4/Colors 3>>]"),
            stream(zlib.compress(sample), b"/Filter/FlateDecode/DecodeParms<</Predictor 2/Columns 5/Colors 3>>"),
            stream(zlib.compress(sample), b"/Filter/FlateDecode/DecodeParms<</Predictor 3>>"),
            stream(lines, fax % b""),
            stream(lines, fax % b"/BlackIs1 true"),
            stream(aligned, fax % b"/EncodedByteAlign true"),
            # Uncompressed mode: its code, literal pixels, and the way back.
            stream(packed("0000001111 1 01 001 0001 00001 000001 000000 10 1 1 1"), fax % b""),
            stream(lines, b"/Filter/CCITTFaxDecode/DecodeParms<</K 0/Columns 16>>"),
            stream(b"\xff\xd8 a photo", b"/Filter/DCTDecode"),
            stream(b"x", b"/Filter/Crypt"),
            stream(b"x", b"/Filter/Nope"),
        ],
        1,
    ):
        f.add(num, body)
    f.all()
    return f.data


FILES = {
    "table": table(),
    "xref_stream": xref_stream(),
    # The range starts so low that the distance to an object does not fit 64 bits.
    "xref_far_range": xref_stream(b"/Index[0 8 -9223372036854775807 2]"),
    "xref_no_predictor": xref_stream(predictor=False),
    "hybrid": hybrid(),
    "damaged": damaged(),
    "damaged_and_cut_off": damaged([(9, b"<</Length 4>>\nstream\nno end")]),
    "lengths": lengths(),
    "page_tree": page_tree(),
    "page_box_error": page_tree(b" 13 0 R"),
    "odd_values": odd_values(),
    "no_page_tree": no_page_tree(),
    "filters": filters(),
    "not_a_pdf": b"Just some text.\n",
    "empty": b"",
}


def encrypted():
    import pikepdf

    plain = File()
    for num, body in enumerate([CATALOG, PAGES, PAGE, stream(b"BT (Hello) Tj ET"), b"<</Title(Secret title)/Empty()/Nested[(a)<</B(b)>>]>>"], 1):
        plain.add(num, body)
    plain.all(b"/Root 1 0 R/Info 5 0 R")
    variants = {
        "r2_rc4_40": dict(R=2, aes=False, metadata=False),
        "r3_rc4_128": dict(R=3, aes=False, metadata=False),
        "r4_rc4": dict(R=4, aes=False, metadata=False),
        "r4_aes_128": dict(R=4, aes=True),
        "r5_aes_256": dict(R=5, aes=True),
        "r6_aes_256": dict(R=6, aes=True),
        "r6_clear_metadata": dict(R=6, aes=True, metadata=False),
        "r6_password": dict(R=6, aes=True, user="needed"),
        "r3_password": dict(R=3, aes=False, metadata=False, user="needed"),
    }
    for name, options in variants.items():
        path = f"{HERE}/{name}.pdf"
        if os.path.exists(path):
            continue
        mode = pikepdf.ObjectStreamMode.generate if name == "r6_aes_256" else pikepdf.ObjectStreamMode.disable
        with pikepdf.open(io.BytesIO(plain.data)) as p:
            if name == "r6_clear_metadata":
                p.Root.Metadata = pikepdf.Stream(p, b"<x/>", Type=pikepdf.Name.Metadata, Subtype=pikepdf.Name.XML)
            p.save(path, encryption=pikepdf.Encryption(**{"owner": "owner", "user": "", **options}), object_stream_mode=mode)


for name, data in FILES.items():
    with open(f"{HERE}/{name}.pdf", "wb") as out:
        out.write(data)
encrypted()
for name in sorted(os.listdir(HERE)):
    if name.endswith(".pdf"):
        with open(f"{HERE}/{name}", "rb") as f, open(f"{HERE}/{name[:-4]}.txt", "w") as out:
            out.write(dump(f.read()))

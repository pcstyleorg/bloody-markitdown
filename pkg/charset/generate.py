#!/usr/bin/env python3
"""Writes `tables.blood` from the codecs of the running Python, which must be 3.12.

    /home/user/workspace/upstream/venv/bin/python -I pkg/charset/generate.py

Every table is read back from Python's own decoders, never from a mapping file, so the port
decodes what Python decodes. The multibyte tables mirror the charsets CPython's
`Modules/cjkcodecs` keeps (JIS X 0208, GB2312, Big5, KS X 1001 and their extensions); an
extension table holds only the cells where the codec's answer differs from what its base charset
gives, which is exactly what the C decoder's lookup order makes observable.

Encodings used in the generated strings, all over the alphabet A-Za-z0-9+/ (`B64`):

- fixed3: a value below 2**18 as three digits, most significant first; 0 means "undefined".
- varint: groups of five bits, least significant first, with 32 added to every group but the last.
- dbcs table: an index of 8 characters per lead byte (bottom and top trail byte in hex, then the
  row's offset into the data as four digits), and data of one fixed3 per cell. A value of
  0x30000 + k is the k-th entry of PAIRS, two code points written as two fixed3.
- single-byte table: runs over the 256 bytes, each a varint length and a varint code, where 0 is
  an undefined run and otherwise code - 1 is the zigzag delta from the code point that would
  follow the previous run.
"""

import codecs
import encodings
import encodings.aliases
import importlib
import os
import pkgutil
import sys

assert sys.version_info[:2] == (3, 12), "run with Python 3.12"

B64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
PAIR_BASE = 0x30000
PAIRS = []


def fixed3(v):
    assert 0 <= v < 1 << 18, v
    return B64[v >> 12] + B64[(v >> 6) & 63] + B64[v & 63]


def varint(v):
    assert v >= 0
    out = ""
    while True:
        d, v = v & 31, v >> 5
        if v:
            out += B64[d | 32]
        else:
            return out + B64[d]


def dec(codec, data):
    """The text Python decodes `data` to, or None when it fails."""
    try:
        return data.decode(codec)
    except UnicodeDecodeError:
        return None


def value(s):
    """A decoded cell as a table value: one code point, or a pair."""
    if s is None:
        return 0
    if len(s) == 1:
        assert 0 < ord(s) < PAIR_BASE, hex(ord(s))
        return ord(s)
    assert len(s) == 2, repr(s)
    pair = (ord(s[0]), ord(s[1]))
    if pair not in PAIRS:
        PAIRS.append(pair)
    return PAIR_BASE + PAIRS.index(pair)


def dbcs(cells):
    """An index string and a data string for {(lead, trail): value}, value != 0."""
    leads = sorted({c for c, _ in cells})
    lo, hi = leads[0], leads[-1]
    index, data, offset = "", "", 0
    for c in range(lo, hi + 1):
        trails = sorted(t for (l, t) in cells if l == c)
        if not trails:
            index += "ff00" + fixed3(0)[:1] + fixed3(0)
            continue
        bottom, top = trails[0], trails[-1]
        index += "%02x%02x" % (bottom, top) + B64[(offset >> 18) & 63] + fixed3(offset & 0x3FFFF)
        for t in range(bottom, top + 1):
            data += fixed3(cells.get((c, t), 0))
        offset += top - bottom + 1
    return lo, hi, index, data


# --- names -------------------------------------------------------------------------------------

def codec_modules():
    """{module: (codec name, is text)} for every module `encodings.search_function` accepts."""
    out = {}
    for m in sorted(x.name for x in pkgutil.iter_modules(encodings.__path__)):
        try:
            mod = importlib.import_module("encodings." + m)
        except ImportError:
            continue
        if not hasattr(mod, "getregentry"):
            continue
        info = codecs.lookup(m)
        out[m] = (info.name, getattr(info, "_is_text_encoding", True))
    return out


# --- single-byte codecs ------------------------------------------------------------------------

def single_byte_names(modules):
    out = []
    for m in modules:
        src = open(importlib.import_module("encodings." + m).__file__).read()
        if "charmap_decode" in src:
            out.append(modules[m][0])
    return sorted(set(out))


def single_byte(name):
    values = []
    for b in range(256):
        s = dec(name, bytes([b]))
        assert s is None or len(s) == 1
        values.append(None if s is None else ord(s))
    out, expected, i = "", 0, 0
    while i < 256:
        j = i + 1
        if values[i] is None:
            while j < 256 and values[j] is None:
                j += 1
            out += varint(j - i) + varint(0)
        else:
            while j < 256 and values[j] is not None and values[j] == values[j - 1] + 1:
                j += 1
            delta = values[i] - expected
            out += varint(j - i) + varint((delta << 1 if delta >= 0 else (-delta << 1) - 1) + 1)
            expected = values[j - 1] + 1
        i = j
    return out


# --- multibyte charsets ------------------------------------------------------------------------

R94 = range(0x21, 0x7F)


def plane94(decode):
    cells = {}
    for c1 in R94:
        for c2 in R94:
            v = value(decode(c1, c2))
            if v:
                cells[(c1, c2)] = v
    return cells


def look(table, c1, c2):
    return table.get((c1, c2), 0)


def ext(codec, leads, base):
    """The cells where `codec` answers other than `base(c, c2)` does."""
    cells = {}
    for c in leads:
        for c2 in range(256):
            got = value(dec(codec, bytes([c, c2])))
            if got != base(c, c2):
                assert got, (codec, hex(c), hex(c2))
                cells[(c, c2)] = got
    return cells


def tables():
    t = {}
    t["JIS0208"] = plane94(lambda a, b: dec("euc_jp", bytes([a | 0x80, b | 0x80])))
    t["JIS0212"] = plane94(lambda a, b: dec("euc_jp", bytes([0x8F, a | 0x80, b | 0x80])))
    jis0208 = t["JIS0208"]

    def cp932_base(c, c2):
        if (0x81 <= c <= 0x9F) or (0xE0 <= c <= 0xEA):
            if c2 < 0x40 or (0x7E < c2 < 0x80) or c2 > 0xFC:
                return 0
            a = c - 0x81 if c < 0xE0 else c - 0xC1
            b = c2 - 0x40 if c2 < 0x80 else c2 - 0x41
            a = 2 * a + (0 if b < 0x5E else 1) + 0x21
            b = (b if b < 0x5E else b - 0x5E) + 0x21
            return look(jis0208, a, b)
        if 0xF0 <= c <= 0xF9 and (0x40 <= c2 <= 0x7E or 0x80 <= c2 <= 0xFC):
            return 0xE000 + 188 * (c - 0xF0) + (c2 - 0x40 if c2 < 0x80 else c2 - 0x41)
        return 0

    t["CP932EXT"] = ext("cp932", [c for c in range(0x81, 0xFD) if not 0xA0 <= c <= 0xDF], cp932_base)

    # JIS X 0213 plane 1 as shift_jis_2004 reads it: JIS X 0208 first, then the 2004 additions.
    p1 = {}
    for c in list(range(0x81, 0xA0)) + list(range(0xE0, 0xF0)):
        for c2 in list(range(0x40, 0x7F)) + list(range(0x80, 0xFD)):
            a = c - 0x81 if c < 0xE0 else c - 0xC1
            b = c2 - 0x40 if c2 < 0x80 else c2 - 0x41
            a = 2 * a + (0 if b < 0x5E else 1) + 0x21
            b = (b if b < 0x5E else b - 0x5E) + 0x21
            v = value(dec("shift_jis_2004", bytes([c, c2])))
            if v:
                p1[(a, b)] = v
    t["JIS0213A"] = p1
    t["JIS0213B"] = plane94(lambda a, b: dec("iso2022_jp_2004", b"\x1b$(P" + bytes([a, b])))

    t["GB2312"] = plane94(lambda a, b: dec("gb2312", bytes([a | 0x80, b | 0x80])))
    gb2312 = t["GB2312"]
    special = {(0xA1, 0xAA): 0x2014, (0xA8, 0x44): 0x2015, (0xA1, 0xA4): 0x00B7}

    def gbk_base(c, c2):
        if (c, c2) in special:
            return special[(c, c2)]
        return look(gb2312, c ^ 0x80, c2 ^ 0x80)

    t["GBKEXT"] = ext("gbk", range(0x81, 0xFF), gbk_base)
    gbkext = t["GBKEXT"]

    def gb18030_base(c, c2):
        return gbk_base(c, c2) or look(gbkext, c, c2)

    cells = {}
    for c in range(0x81, 0xFF):
        for c2 in range(256):
            if 0x30 <= c2 <= 0x39:
                continue
            got = value(dec("gb18030", bytes([c, c2])))
            if got != gb18030_base(c, c2):
                assert got
                cells[(c, c2)] = got
    t["GB18030EXT"] = cells

    t["BIG5"] = {(c, c2): value(dec("big5", bytes([c, c2])))
                 for c in range(0x80, 0x100) for c2 in range(256)
                 if dec("big5", bytes([c, c2])) is not None}
    big5 = t["BIG5"]
    t["CP950EXT"] = ext("cp950", range(0x80, 0x100), lambda c, c2: look(big5, c, c2))

    def hkscs_base(c, c2):
        if not (0xC6 <= c <= 0xC8) or (c < 0xC7 and c2 < 0xA1):
            return look(big5, c, c2)
        return 0

    t["HKSCS"] = ext("big5hkscs", range(0x80, 0x100), hkscs_base)

    t["KSX1001"] = plane94(lambda a, b: dec("iso2022_kr", b"\x1b$)C\x0e" + bytes([a, b])))
    ksx = t["KSX1001"]
    t["CP949EXT"] = ext("cp949", range(0x80, 0x100), lambda c, c2: look(ksx, c ^ 0x80, c2 ^ 0x80))
    return t


def gb18030_ranges():
    """[(base, first)]: four-byte sequence number `base` decodes to `first`, and so on up."""
    out = []
    for lseq in range(39420):
        c, r = divmod(lseq, 12600)
        c2, r = divmod(r, 1260)
        c3, c4 = divmod(r, 10)
        s = dec("gb18030", bytes([c + 0x81, c2 + 0x30, c3 + 0x81, c4 + 0x30]))
        cp = ord(s)
        if not out or out[-1][1] - out[-1][0] != cp - lseq:
            out.append((lseq, cp))
    return out


# --- output ------------------------------------------------------------------------------------

def blood_str(s):
    assert all(ch in B64 or ch in ",:;|-_." or ch.isalnum() for ch in s), s[:80]
    return '"' + s + '"'


def main():
    from charset_normalizer.constant import IANA_SUPPORTED

    modules = codec_modules()
    aliases = encodings.aliases.aliases
    lines = [
        "namespace markitdown.charset",
        "",
        "// Generated by generate.py from Python %d.%d.%d. Do not edit." % sys.version_info[:3],
        "",
        "/// `encodings.aliases.aliases`: `normalized label:module|`.",
        "const ALIASES: str = " + blood_str("".join("%s:%s|" % kv for kv in sorted(aliases.items()))),
        "",
        "/// Every module `encodings.search_function` imports: `module:codec name:text|`, where text",
        "/// is 1 for a text encoding.",
        "const MODULES: str = " + blood_str("".join(
            "%s:%s:%d|" % (m, n, 1 if text else 0) for m, (n, text) in sorted(modules.items()))),
        "",
        "/// `charset_normalizer.constant.IANA_SUPPORTED`, in order.",
        "const SUPPORTED: str = " + blood_str(",".join(IANA_SUPPORTED)),
        "",
    ]
    sb = single_byte_names(modules)
    lines.append("/// The charmap codecs: `codec name:runs|`.")
    lines.append("const SINGLE_BYTE: str = " + blood_str("".join("%s:%s|" % (n, single_byte(n)) for n in sb)))
    lines.append("")
    for name, cells in tables().items():
        lo, hi, index, data = dbcs(cells)
        lines.append("const %s_LO: u8 = 0x%02X" % (name, lo))
        lines.append("const %s_HI: u8 = 0x%02X" % (name, hi))
        lines.append("const %s_INDEX: str = %s" % (name, blood_str(index)))
        lines.append("const %s_DATA: str = %s" % (name, blood_str(data)))
        lines.append("")
    lines.append("/// Code point pairs some cells decode to.")
    lines.append("const PAIRS: str = " + blood_str("".join(fixed3(a) + fixed3(b) for a, b in PAIRS)))
    lines.append("")
    ranges = gb18030_ranges()
    lines.append("/// GB18030 four-byte BMP ranges: sequence number and first code point, as fixed3 each.")
    lines.append("const GB18030_RANGES: str = " + blood_str("".join(fixed3(b) + fixed3(f) for b, f in ranges)))
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tables.blood")
    with open(out, "w") as f:
        f.write("\n".join(lines) + "\n")
    print("wrote", out, os.path.getsize(out), "bytes")


def testdata():
    """testdata/decode.txt: `label, input, strict result, replace result` in hex, one case a line.
    The strict result is `S` and the UTF-8 text, or `E` and the exception's message."""
    import random
    from charset_normalizer.constant import IANA_SUPPORTED

    rnd = random.Random(1)
    lines = []
    for name in sorted(set(IANA_SUPPORTED)) + ["utf_8_sig"]:
        pool = sorted({ch for b in range(256) for ch in (dec(name, bytes([b, rnd.randrange(256)])) or "")})
        if name.startswith("utf") or not pool:
            pool = [chr(rnd.randrange(0x20, 0x3000)) for _ in range(200)] + ["\U0001F600"]
        for k in range(6):
            text = "".join(rnd.choice(pool) for _ in range(rnd.randint(1, 12)))
            try:
                data = bytearray(text.encode(name))
            except UnicodeEncodeError:
                continue
            for _ in range(k % 3):
                data.insert(rnd.randint(0, len(data)), rnd.randrange(128, 256))
            data = bytes(data)
            try:
                strict = "S" + data.decode(name).encode().hex()
            except UnicodeDecodeError as e:
                strict = "E" + str(e).encode().hex()
            lines.append("\t".join([name, data.hex(), strict, data.decode(name, "replace").encode().hex()]))
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "testdata", "decode.txt")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        f.write("\n".join(lines) + "\n")
    print("wrote", out, len(lines), "cases")


if __name__ == "__main__":
    main()
    testdata()

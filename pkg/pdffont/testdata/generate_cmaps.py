"""Writes ../cmaps.blood and cmaps.txt from the CMaps and Unicode maps that pdfminer.six ships.

Run with the original's interpreter: `python generate_cmaps.py`. Each map is stored as its
differences from a similar one, deflated and in base64. `unpack` below reads the format the way
cmap.blood does, and every map is compared with pdfminer's before it is written.
"""

import base64
import glob
import gzip
import json
import os
import zlib

import pdfminer
from pdfminer.cmapdb import CMapDB

HERE = os.path.dirname(os.path.abspath(__file__))
CMAPS = os.path.join(os.path.dirname(pdfminer.__file__), "cmap")

# The base of each CMap: whichever leaves the smallest difference. A vertical map without an entry
# is based on its horizontal one, and a UTF-8 or UTF-32 map on the UTF-16 one, recoded.
BASES = {
    "78-EUC-H": "EUC-H", "78-H": "H", "78-RKSJ-H": "78ms-RKSJ-H", "78ms-RKSJ-H": "90ms-RKSJ-H",
    "83pv-RKSJ-H": "90pv-RKSJ-H", "90ms-RKSJ-H": "90msp-RKSJ-H", "90ms-RKSJ-V": "90msp-RKSJ-V",
    "90msp-RKSJ-H": "RKSJ-H", "90pv-RKSJ-H": "RKSJ-H", "Add-H": "H", "Add-RKSJ-H": "RKSJ-H",
    "B5pc-H": "B5-H", "B5pc-V": "B5-V", "ETHK-B5-H": "HKgccs-B5-H", "ETen-B5-H": "B5-H",
    "Ext-H": "78-H", "Ext-RKSJ-H": "78ms-RKSJ-H", "GBK-EUC-H": "GB-EUC-H", "GBK2K-H": "GBKp-EUC-H",
    "GBKp-EUC-H": "GBK-EUC-H", "GBKp-EUC-V": "GBK-EUC-V", "GBT-EUC-H": "GB-EUC-H", "GBT-H": "GB-H",
    "GBTpc-EUC-H": "GBT-EUC-H", "GBTpc-EUC-V": "GBT-EUC-V", "GBpc-EUC-H": "GB-EUC-H",
    "GBpc-EUC-V": "GB-EUC-V", "HKdla-B5-H": "HKm471-B5-H", "HKdlb-B5-H": "B5-H",
    "HKgccs-B5-H": "B5-H", "HKm314-B5-H": "B5-H", "HKm471-B5-H": "B5-H", "HKscs-B5-H": "ETHK-B5-H",
    "HKscs-B5-V": "ETHK-B5-V", "Hankaku-H": "Roman-H", "KSCms-UHC-H": "KSCms-UHC-HW-H",
    "KSCms-UHC-V": "KSCms-UHC-HW-V", "KSCms-UHC-HW-H": "KSC-EUC-H", "KSCms-UHC-HW-V": "KSC-EUC-V",
    "KSCpc-EUC-H": "KSC-EUC-H", "NWP-H": "Ext-H", "UniCNS-UTF16-H": "UniCNS-UCS2-H",
    "UniGB-UTF16-H": "UniGB-UCS2-H", "UniJIS-UTF16-H": "UniJIS-UCS2-H", "UniKS-UTF16-H": "UniKS-UCS2-H",
    "UniJIS2004-UTF16-H": "UniJIS-UTF16-H", "UniJISX0213-UTF32-H": "UniJIS-UTF32-H",
    "UniJISX0213-UTF32-V": "UniJIS-UTF32-V", "UniJISX02132004-UTF32-H": "UniJIS2004-UTF32-H",
    "UniJISX02132004-UTF32-V": "UniJIS2004-UTF32-V",
}
RECODINGS = {"": None, "Utf8": "utf-8", "Utf32": "utf-32-be"}


def base_of(name):
    if name in BASES:
        return BASES[name], ""
    for part, recoding in (("-UTF8-", "Utf8"), ("-UTF32-", "Utf32")):
        if part in name:
            return name.replace(part, "-UTF16-"), recoding
    if name.endswith("-V"):
        return name[:-1] + "H", ""
    if name == "V":
        return "H", ""
    return None, ""


def flatten(tree, prefix=b""):
    for key, value in tree.items():
        code = prefix + bytes([int(key)])
        if isinstance(value, dict):
            assert value
            yield from flatten(value, code)
        else:
            yield code, value


def nested(tree):
    return {int(k): nested(v) if isinstance(v, dict) else v for k, v in tree.items()}


def varint(n):
    out = bytearray()
    while n >= 128:
        out.append(n & 127 | 128)
        n >>= 7
    out.append(n)
    return bytes(out)


def signed(n):
    """0 is left for "none"."""
    return varint((n * 2 if n >= 0 else -n * 2 - 1) + 1)


def pack_codes(changes):
    """Runs of codes: all their places, then all their lengths, then all their first ids.

    A place is the gap since the run before, plus one; 0 and a byte count start the codes of
    another length. An id is relative to the one after the run before; 0 removes the codes.
    """
    runs = []
    for code, cid in sorted(changes.items(), key=lambda e: (len(e[0]), e[0])):
        size, at = len(code), int.from_bytes(code, "big")
        if runs:
            last = runs[-1]
            if last[0] == size and last[1] + last[2] == at and cid == (None if last[3] is None else last[3] + last[2]):
                last[2] += 1
                continue
        runs.append([size, at, 1, cid])
    places, counts, cids = b"", b"", b""
    size = end = cid_end = 0
    for run_size, at, count, cid in runs:
        if run_size != size:
            places += varint(0) + varint(run_size)
            size, end = run_size, 0
        places += varint(at - end + 1)
        counts += varint(count)
        end = at + count
        if cid is None:
            cids += varint(0)
        else:
            cids += signed(cid - cid_end)
            cid_end = cid + count
    return varint(len(runs)) + places + counts + cids


def pack_text(old, new):
    """Every id's character relative to the one after the id before, 0 for one that stays."""
    out, last = b"", 0
    for cid in range(max(new) + 1):
        if new.get(cid) == old.get(cid):
            out += varint(0)
        else:
            out += signed(new[cid] - last)
            last = new[cid] + 1
    return out


class Reader:
    def __init__(self, data):
        self.data, self.at = data, 0

    def varint(self):
        n = shift = 0
        while True:
            b = self.data[self.at]
            self.at += 1
            n |= (b & 127) << shift
            shift += 7
            if b < 128:
                return n

    def signed(self):
        n = self.varint()
        if n == 0:
            return None
        n -= 1
        return -(n + 1) // 2 if n & 1 else n // 2


def unpack_codes(data, recoding, tree):
    r = Reader(data)
    runs = [[0, 0, 0] for _ in range(r.varint())]
    size = 0
    for run in runs:
        gap = r.varint()
        if gap == 0:
            size = r.varint()
            gap = r.varint()
        run[0], run[1] = size, gap - 1
    for run in runs:
        run[2] = r.varint()
    size = end = cid = 0
    for run_size, gap, count in runs:
        if run_size != size:
            size, end = run_size, 0
        at = end + gap
        end = at + count
        delta = r.signed()
        for i in range(count):
            code = (at + i).to_bytes(size, "big")
            if recoding:
                code = code.decode("utf-16-be").encode(recoding)
            node = tree
            for b in code[:-1]:
                node = node.setdefault(b, {})
                assert isinstance(node, dict)
            if delta is None:
                del node[code[-1]]
            else:
                assert not isinstance(node.get(code[-1]), dict)
                node[code[-1]] = cid + delta + i
        if delta is not None:
            cid += delta + count
    assert r.at == len(data)


def prune(tree):
    """Drops the nodes that removals emptied: a byte that leads nowhere is skipped alone."""
    for key, value in list(tree.items()):
        if isinstance(value, dict):
            prune(value)
            if not value:
                del tree[key]
    return tree


def unpack(name, entries, recoding=""):
    base, own, _, data = entries[name]
    tree = unpack(base, entries, recoding or own) if base else {}
    unpack_codes(zlib.decompress(data, -15), RECODINGS[recoding or own], tree)
    return tree


def deflate(data):
    c = zlib.compressobj(9, zlib.DEFLATED, -15, 9)
    return c.compress(data) + c.flush()


entries, texts, total = {}, [], 0
codes = {}
for path in sorted(glob.glob(os.path.join(CMAPS, "*.json.gz"))):
    name = os.path.basename(path)[: -len(".json.gz")]
    with gzip.open(path, "rt", encoding="utf-8") as f:
        data = json.load(f)
    if "CODE2CID" in data:
        codes[name] = data
        continue
    across, down = ({int(k): ord(v) for k, v in data[key].items()} for key in ("CID2UNICHR_H", "CID2UNICHR_V"))
    assert set(across) <= set(down) and max(down) < 65536
    texts.append((name, deflate(pack_text({}, across)), deflate(pack_text(across, down))))

flat = {name: dict(flatten(data["CODE2CID"])) for name, data in codes.items()}
for name, data in codes.items():
    base, recoding = base_of(name)
    old = {}
    if base:
        old = flat[base]
        if recoding:
            old = {c.decode("utf-16-be").encode(RECODINGS[recoding]): v for c, v in old.items()}
            # Differences are written in the base's encoding.
            back = {c.decode(RECODINGS[recoding]).encode("utf-16-be"): v for c, v in flat[name].items()}
            changes = {c: v for c, v in back.items() if flat[base].get(c) != v}
            changes.update({c: None for c in flat[base] if c not in back})
    if not recoding:
        changes = {c: v for c, v in flat[name].items() if old.get(c) != v}
        changes.update({c: None for c in old if c not in flat[name]})
    entries[name] = (base, recoding, bool(data["IS_VERTICAL"]), deflate(pack_codes(changes)))
for name, data in codes.items():
    assert prune(unpack(name, entries)) == nested(data["CODE2CID"]), name

out = [
    "// Written by testdata/generate_cmaps.py from the CMaps in pdfminer.six. Do not edit.",
    "namespace markitdown.pdffont",
    "",
    "/// The predefined CMap `name`: the CMap it is based on, how that one's codes are recoded,",
    "/// whether it is vertical, and what differs.",
    "priv fn packed_cmap(name: str) -> Option<PackedCmap> {",
    "    let found = match name {",
]
for name, (base, recoding, vertical, data) in entries.items():
    total += len(data)
    fields = []
    if base:
        fields.append(f'base: "{base}"')
    if recoding:
        fields.append(f"recoding: .{recoding}")
    if vertical:
        fields.append("vertical: true")
    fields.append(f'data: "{base64.b64encode(data).decode().rstrip("=")}"')
    out.append(f'        "{name}" => PackedCmap {{ {", ".join(fields)} }},')
out += [
    "        _ => return .None,",
    "    }",
    "    .Some(found)",
    "}",
    "",
    "/// The characters of a predefined collection, such as `Adobe-Japan1`, across and what differs down.",
    "priv fn packed_text(collection: str) -> Option<(str, str)> {",
    "    let found = match collection {",
]
for name, across, down in texts:
    total += len(across) + len(down)
    a, d = (base64.b64encode(x).decode().rstrip("=") for x in (across, down))
    out.append(f'        "{name.removeprefix("to-unicode-")}" => ("{a}", "{d}"),')
out += ["        _ => return .None,", "    }", "    .Some(found)", "}"]
with open(os.path.join(HERE, "..", "cmaps.blood"), "w", encoding="ascii") as f:
    f.write("\n".join(out) + "\n")

# What the original makes of a few codes of every map, for cmap_tests.blood. The stray 0xFF leads
# nowhere in most CMaps.
samples = []
for name, table in flat.items():
    shown = sorted(table)
    shown = b"".join(shown[:: len(shown) // 7]) + b"\xff" + shown[0]
    cmap = CMapDB.get_cmap(name)
    samples.append(" ".join([name, "V" if cmap.is_vertical() else "H", shown.hex(), *map(str, cmap.decode(shown))]))
for name, _, _ in texts:
    name = name.removeprefix("to-unicode-")
    across, down = (CMapDB.get_unicode_map(name, v).cid2unichr for v in (False, True))
    turned = [cid for cid in down if across.get(cid) != down[cid]]
    cids = [*range(1, max(down) + 9, 997), *turned[::7]]
    for way, table in (("H", across), ("V", down)):
        samples.append(" ".join([name, way, *(f"{cid}={ord(table.get(cid, chr(0))):x}" for cid in cids)]))
with open(os.path.join(HERE, "cmaps.txt"), "w", encoding="ascii") as f:
    f.write("\n".join(samples) + "\n")
print(f"{len(entries)} CMaps and {len(texts)} Unicode maps: {total} bytes deflated")

"""Writes the .xlsb files here, and what the original makes of the same workbooks as .xlsx.

  python testdata/xlsb/generate.py

Nothing but Excel writes .xlsb, so `to_xlsb` encodes the records of [MS-XLSB] itself. `to_xlsx`
gives the same workbook to openpyxl. `<name>.md` is what the original's XlsxConverter prints for it.
"""
import io, pathlib, re, struct, warnings, zipfile

import openpyxl
from markitdown import StreamInfo
from markitdown.converters import XlsxConverter

HERE = pathlib.Path(__file__).parent
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
CONTENT_TYPES = (
    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
    '<Default Extension="bin" ContentType="application/vnd.ms-excel.sheet.binary.macroEnabled.main"/>'
    '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/></Types>'
)
ERRORS = {"#NULL!": 0, "#DIV/0!": 7, "#VALUE!": 15, "#REF!": 23, "#NAME?": 29, "#NUM!": 36, "#N/A": 42}


class Cell:
    """`kind` is number, text, bool, error or blank, and `form` the way .xlsb stores it."""

    def __init__(self, kind, value=None, form="long", fmt=0):
        self.kind, self.value, self.form, self.fmt = kind, value, form, fmt


class Sheet:
    def __init__(self, name, cells, state="visible", chart=False):
        self.name, self.cells, self.state, self.chart = name, cells, state, chart


class Book:
    """`cells` of a sheet are by (row, column) from 0. A `fmt` is a built-in id or a format's text."""

    def __init__(self, sheets, date1904=False):
        self.sheets, self.date1904 = sheets, date1904


def record(kind, body=b""):
    head = bytes([kind]) if kind < 128 else bytes([kind & 127 | 128, kind >> 7])
    size = len(body)
    while size > 127:
        head += bytes([size & 127 | 128])
        size >>= 7
    return head + bytes([size]) + body


def wide(text):
    data = text.encode("utf-16-le", "surrogatepass")
    return struct.pack("<I", len(data) // 2) + data


def rk(x):
    """`x` as an RkNumber, or None."""
    for divided in (0, 1):
        y = x * 100 if divided else x
        if y == int(y) and -(2**29) <= y < 2**29 and (not divided or int(y) / 100 == x):
            return (int(y) & 0x3FFFFFFF) << 2 | 2 | divided
        bits = struct.unpack("<Q", struct.pack("<d", y))[0]
        if bits & 0x3FFFFFFFF == 0 and (not divided or y / 100 == x):
            return bits >> 32 | divided
    return None


def cell_record(cell, column, previous, style, strings):
    """The record of a cell. A short form is only used right after the cell before."""
    short = cell.form == "short" and column == previous + 1
    formula = cell.form == "formula"
    head = (b"" if short else struct.pack("<I", column)) + struct.pack("<I", style)
    # The end of a formula: its flags, and an empty expression.
    tail = b"\0\0" + bytes(8) if formula else b""
    if cell.kind == "blank":
        return record(12 if short else 1, head)
    if cell.kind == "bool":
        return record(10 if formula else 15 if short else 4, head + bytes([cell.value]) + tail)
    if cell.kind == "error":
        return record(11 if formula else 14 if short else 3, head + bytes([ERRORS[cell.value]]) + tail)
    if cell.kind == "number":
        small = rk(cell.value)
        if small is not None and not formula and cell.form != "real":
            return record(13 if short else 2, head + struct.pack("<I", small))
        return record(9 if formula else 16 if short else 5, head + struct.pack("<d", cell.value) + tail)
    if formula:
        return record(8, head + wide(cell.value) + tail)
    if cell.form in ("inline", "short inline"):
        return record(6, head + wide(cell.value))
    if cell.form == "rich":
        # One run of formatting, from the first character.
        return record(62, head + b"\1" + wide(cell.value) + struct.pack("<IHH", 1, 0, 0))
    index = strings.setdefault(cell.value, len(strings))
    return record(18 if short else 7, head + struct.pack("<I", index))


def relationships(links):
    body = "".join(f'<Relationship Id="{i}" Type="{REL}/{kind}" Target="{target}"/>' for i, kind, target in links)
    return f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{body}</Relationships>'


def to_xlsb(book):
    strings, formats, parts = {}, [0], {"[Content_Types].xml": CONTENT_TYPES}
    links = [("rS", "styles", "styles.bin"), ("rT", "sharedStrings", "sharedStrings.bin")]
    bundle = b""
    for n, sheet in enumerate(book.sheets, 1):
        folder = "chartsheets" if sheet.chart else "worksheets"
        links.append((f"rId{n}", folder[:-1], f"{folder}/sheet{n}.bin"))
        hidden = ("visible", "hidden", "veryHidden").index(sheet.state)
        bundle += record(156, struct.pack("<II", hidden, n) + wide(f"rId{n}") + wide(sheet.name))
        out, row, previous = record(129) + record(145), None, -1
        for (r, c), cell in sorted(sheet.cells.items()):
            if r != row:
                out += record(0, struct.pack("<IIHBBBI", r, 0, 300, 0, 0, 0, 0))
                row, previous = r, -1
            if cell.fmt not in formats:
                formats.append(cell.fmt)
            out += cell_record(cell, c, previous, formats.index(cell.fmt), strings)
            previous = c
        parts[f"xl/{folder}/sheet{n}.bin"] = out + record(146) + record(130)
    custom = [f for f in formats if isinstance(f, str)]
    ids = {f: 164 + custom.index(f) if isinstance(f, str) else f for f in formats}
    xf = lambda parent, fmt: record(47, struct.pack("<HHHHHBBI", parent, fmt, 0, 0, 0, 0, 0, 0x1010))
    parts["xl/styles.bin"] = (
        record(278) + b"".join(record(44, struct.pack("<H", ids[f]) + wide(f)) for f in custom)
        # The list of named styles comes first, and must not be taken for the cells'.
        + record(626, struct.pack("<I", 1)) + xf(0xFFFF, 14) + record(627)
        + record(617, struct.pack("<I", len(formats))) + b"".join(xf(0, ids[f]) for f in formats) + record(618) + record(279)
    )
    parts["xl/sharedStrings.bin"] = (
        record(159, struct.pack("<II", len(strings), len(strings))) + b"".join(record(19, b"\0" + wide(s)) for s in strings) + record(160)
    )
    parts["xl/workbook.bin"] = (
        record(131) + record(153, struct.pack("<III", 0x10020 | book.date1904, 0, 0)) + record(143) + bundle + record(144) + record(132)
    )
    parts["xl/_rels/workbook.bin.rels"] = relationships(links)
    parts["_rels/.rels"] = relationships([("rId1", "officeDocument", "xl/workbook.bin")])
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in parts.items():
            z.writestr(zipfile.ZipInfo(name), data, zipfile.ZIP_DEFLATED)
    return out.getvalue()


def as_excel_writes(text):
    """The escapes of XML text in .xlsx files, which openpyxl leaves to its caller."""
    text = re.sub("_(?=x[0-9a-fA-F]{4}_)", "_x005F_", text)
    return re.sub("[\0-\x08\x0b-\x1f￾￿]", lambda m: f"_x{ord(m[0]):04X}_", text)


def to_xlsx(book):
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    if book.date1904:
        wb.epoch = openpyxl.utils.datetime.CALENDAR_MAC_1904
    for sheet in book.sheets:
        if sheet.chart:
            ws = wb.create_chartsheet(sheet.name)
            ws.add_chart(openpyxl.chart.BarChart())
        else:
            ws = wb.create_sheet(sheet.name)
        ws.sheet_state = sheet.state
        for (r, c), cell in sheet.cells.items():
            at = ws.cell(r + 1, c + 1)
            at.number_format = cell.fmt if isinstance(cell.fmt, str) else openpyxl.styles.numbers.BUILTIN_FORMATS.get(cell.fmt, "General")
            if cell.kind != "blank":
                at.value = as_excel_writes(cell.value) if cell.kind == "text" else cell.value
                at.data_type = {"number": "n", "text": "s", "bool": "b", "error": "e"}[cell.kind]
    out = io.BytesIO()
    wb.save(out)
    return with_strings_as_excel(book, out.getvalue())


def with_strings_as_excel(book, xlsx):
    """openpyxl writes every text into its cell. Excel shares them, and marks results of formulas."""
    table = []

    def moved(cells, m):
        letters, row, attributes, body = m.groups("")
        cell = cells[int(row) - 1, openpyxl.utils.column_index_from_string(letters) - 1]
        if cell.form == "formula":
            return f'<c r="{letters}{row}"{attributes} t="str"><v>{re.sub("<.*?>", "", body, flags=re.S)}</v></c>'
        table.append(f"<si>{body}</si>")
        return f'<c r="{letters}{row}"{attributes} t="s"><v>{len(table) - 1}</v></c>'

    sheets = {f"xl/worksheets/sheet{n}.xml": s.cells for n, s in enumerate((s for s in book.sheets if not s.chart), 1)}
    cell = re.compile(r'<c r="([A-Z]+)(\d+)"([^>]*?) t="inlineStr">(?:<is>(.*?)</is>)?</c>', re.S)
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(xlsx)) as old, zipfile.ZipFile(out, "w") as new:
        parts = {name: old.read(name).decode() for name in old.namelist()}
        for name, cells in sheets.items():
            parts[name] = cell.sub(lambda m: moved(cells, m), parts[name])
            assert "inlineStr" not in parts[name]
        main = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
        parts["xl/sharedStrings.xml"] = f'<sst xmlns="{main}">{"".join(table)}</sst>'
        kind = "application/vnd.openxmlformats-officedocument.spreadsheetml.sharedStrings+xml"
        parts["[Content_Types].xml"] = parts["[Content_Types].xml"].replace(
            "</Types>", f'<Override PartName="/xl/sharedStrings.xml" ContentType="{kind}"/></Types>'
        )
        for name, data in parts.items():
            new.writestr(name, data)
    return out.getvalue()


def original(xlsx):
    try:
        return XlsxConverter().convert(io.BytesIO(xlsx), StreamInfo(extension=".xlsx")).markdown
    except Exception as e:
        return f"!{type(e).__name__}: {e}"


def number(x, form="long", fmt=0):
    return Cell("number", x, form, fmt)


def text(s, form="long"):
    return Cell("text", s, form)


def table(*columns):
    return {(r, c): cell for c, column in enumerate(columns) for r, cell in enumerate(column) if cell}


SERIALS = [0, 0.25, 0.999999999, 1, 59, 60, 61, 1462, 44927, 44927.123456789, 2958465, 2958466, -1, -0.5, 1e12]
FORMATS = [
    14, 18, 21, 22, 46, 47, 9, 27, "yyyy\\-mm\\-dd", "0.00", "[Red]0", '0" days"', "[h]:mm", "[$-409]d\\ mmm;@", "0;d", "\\d0", "[mm]:ss.0",
]
BOOKS = {
    "cells": Book([
        Sheet("Numbers", table(
            [text("form"), text("rk"), text("short"), text("real"), text("formula"), text("x")],
            [text("a"), number(-7), number(12.34, "short"), number(1 / 3), number(2.5, "formula"), number(3)],
            [text("b"), number(0.01), number(-536870912), number(536870912, "short"), number(-0.07, "formula")],
            [text("c"), number(1e300), number(2.0**70), number(123456789012345680), number(0.1 + 0.2), number(5e-324)],
        )),
        Sheet("Words", table(
            [text("shared"), text("same"), text("same"), text("a_x0041_b"), text("x005F_"), text("cr\r\nlf\ttab\x01")],
            [text("inline", "inline"), text("short", "short"), text("rich text", "rich"), text("a_x0041_b", "formula"), text(""), text(" pad  ded ")],
            [text("café 中文 \U0001f600", "rich"), text("#N/A"), text("NA"), text("a|b *c* <d>"), text("", "formula"), text("1.50")],
        )),
        Sheet("Others", table(
            [text("bool"), Cell("bool", True), Cell("bool", False, "short"), Cell("bool", True, "formula")],
            [text("error"), Cell("error", "#DIV/0!"), Cell("error", "#N/A", "short"), Cell("error", "#REF!", "formula")],
            [text("both"), Cell("bool", True, "short"), Cell("error", "#NUM!"), text("x")],
            [Cell("blank", form="short"), Cell("blank"), number(4, "short")],
        ), "hidden"),
        Sheet("Chart", {}, chart=True),
        Sheet("Empty", {}),
        Sheet("Blank only", {(3, 3): Cell("blank", fmt=14)}),
        Sheet("Gaps & <more>", {(2, 2): text("C3"), (5, 1): number(1), (5, 4): text("E6"), (9, 9): Cell("blank"), (20, 0): number(9)}, "veryHidden"),
    ]),
    "dates": Book([Sheet("By format", table(*[[text(str(f)), *[number(x, "long", f) for x in SERIALS]] for f in FORMATS]))]),
    "dates1904": Book([
        Sheet("One column", table([text("d")] + [number(x, "real", 14) for x in SERIALS[:-4]])),
        Sheet("Durations", table([number(1.5, "long", "[h]:mm")] + [number(x, "formula", "[h]:mm") for x in SERIALS[:-1]])),
    ], True),
    "nosheet": Book([Sheet("Chart", {}, chart=True)]),
}

if __name__ == "__main__":
    warnings.filterwarnings("ignore")
    for name, book in BOOKS.items():
        (HERE / f"{name}.xlsb").write_bytes(to_xlsb(book))
        (HERE / f"{name}.md").write_bytes(original(to_xlsx(book)).encode())

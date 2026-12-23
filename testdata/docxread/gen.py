"""Make .docx files that cover each element mammoth's reader handles.

Usage: python gen.py OUTDIR  (needs python-docx; SLIM=1 makes the small fixtures in testdata/docxread/docx)
"""
import base64
import io
import os
import sys
import zipfile

import docx
from docx.enum.text import WD_BREAK
from docx.shared import Inches

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)

PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
)
GIF = base64.b64decode("R0lGODlhAQABAIAAAP///wAAACH5BAEAAAAALAAAAAABAAEAAAICRAEAOw==")

_base = io.BytesIO()
docx.Document().save(_base)
BASE = {}
with zipfile.ZipFile(_base) as z:
    for n in z.namelist():
        BASE[n] = z.read(n)

if os.environ.get("SLIM"):
    # Small fixtures for the repository: no thumbnails, themes or 300 KB style sheets.
    for k in ("word/stylesWithEffects.xml", "docProps/thumbnail.jpeg", "word/theme/theme1.xml", "word/fontTable.xml",
              "customXml/item1.xml", "customXml/_rels/item1.xml.rels", "customXml/itemProps1.xml", "word/webSettings.xml"):
        BASE.pop(k, None)
    BASE["word/styles.xml"] = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        '<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/></w:style>'
        '<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/></w:style>'
        '<w:style w:type="character" w:styleId="Strong"><w:name w:val="Strong"/></w:style>'
        '<w:style w:type="table" w:styleId="TableGrid"><w:name w:val="Table Grid"/></w:style>'
        '</w:styles>').encode()

ROOT_OPEN = BASE["word/document.xml"].decode().split("<w:body>")[0]
ROOT_OPEN = ROOT_OPEN.replace(
    "<w:document ",
    '<w:document xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
    'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture" ',
)
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS = (
    f'xmlns:w="{W}" xmlns:r="{R}" '
    'xmlns:w14="http://schemas.microsoft.com/office/word/2010/wordml" '
    'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
    'xmlns:v="urn:schemas-microsoft-com:vml" xmlns:o="urn:schemas-microsoft-com:office:office" '
    'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
    'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
    'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"'
)
RT = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"


def rel(rid, kind, target, external=False):
    mode = ' TargetMode="External"' if external else ""
    t = kind if kind.startswith("http") else RT + kind
    return f'<Relationship Id="{rid}" Type="{t}" Target="{target}"{mode}/>'


def build(name, body, *, rels="", parts=None, remove=(), ct="", doc=None, raw_document=None):
    files = dict(BASE)
    if raw_document is not None:
        files["word/document.xml"] = raw_document.encode() if isinstance(raw_document, str) else raw_document
    elif doc is None:
        files["word/document.xml"] = (ROOT_OPEN + "<w:body>" + body + "</w:body></w:document>").encode()
    if rels:
        r = files["word/_rels/document.xml.rels"].decode()
        files["word/_rels/document.xml.rels"] = r.replace("</Relationships>", rels + "</Relationships>").encode()
    if ct:
        c = files["[Content_Types].xml"].decode()
        files["[Content_Types].xml"] = c.replace("</Types>", ct + "</Types>").encode()
    for k in remove:
        files.pop(k, None)
    for k, v in (parts or {}).items():
        files[k] = v.encode() if isinstance(v, str) else v
    method = zipfile.ZIP_DEFLATED if os.environ.get("SLIM") else zipfile.ZIP_STORED
    with zipfile.ZipFile(os.path.join(OUT, name + ".docx"), "w", compression=method) as z:
        for k, v in files.items():
            z.writestr(k, v)


def p(inner, ppr=""):
    return f"<w:p>{('<w:pPr>' + ppr + '</w:pPr>') if ppr else ''}{inner}</w:p>"


def r(inner, rpr=""):
    return f"<w:r>{('<w:rPr>' + rpr + '</w:rPr>') if rpr else ''}{inner}</w:r>"


def t(text):
    return f'<w:t xml:space="preserve">{text}</w:t>'


def part(root, inner, extra_ns=""):
    return f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:{root} {NS} {extra_ns}>{inner}</w:{root}>'


# --- python-docx API documents ---------------------------------------------------------------

d = docx.Document()
d.add_heading("Title heading", 0)
d.add_heading("Heading one", 1)
para = d.add_paragraph("plain ")
para.add_run("bold").bold = True
para.add_run(" italic").italic = True
para.add_run(" underline").underline = True
run = para.add_run(" caps")
run.font.all_caps = True
run = para.add_run(" small")
run.font.small_caps = True
run = para.add_run(" strike")
run.font.strike = True
run = para.add_run(" sup")
run.font.superscript = True
run = para.add_run(" sub")
run.font.subscript = True
run = para.add_run(" font")
run.font.name = "Courier New"
d.add_paragraph("bullet one", style="List Bullet")
d.add_paragraph("bullet two", style="List Bullet 2")
d.add_paragraph("number one", style="List Number")
d.add_paragraph("quote", style="Intense Quote")
table = d.add_table(rows=3, cols=3)
table.style = "Table Grid"
for i, row in enumerate(table.rows):
    for j, cell in enumerate(row.cells):
        cell.text = f"r{i}c{j} ünï"
table.cell(0, 0).merge(table.cell(0, 1))
table.cell(1, 2).merge(table.cell(2, 2))
d.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
pic_path = os.path.join(OUT, "_pic.png")
with open(pic_path, "wb") as f:
    f.write(PNG)
d.add_picture(pic_path, width=Inches(1))
d.add_paragraph("tab\there").add_run().add_break(WD_BREAK.LINE)
c_para = d.add_paragraph("commented text")
d.add_comment(c_para.runs, text="a comment body", author="  Ann Author ", initials="AA")
d.add_comment(c_para.runs, text="second", author="", initials="")
d.add_paragraph("日本語 текст emoji 😀")
d.save(os.path.join(OUT, "pydocx_basic.docx"))
os.remove(pic_path)

d = docx.Document()
d.save(os.path.join(OUT, "pydocx_empty.docx"))

# --- raw XML documents -----------------------------------------------------------------------

build("runs", "".join([
    p(r(t("b"), "<w:b/>") + r(t("b0"), '<w:b w:val="0"/>') + r(t("bfalse"), '<w:b w:val="false"/>') + r(t("btrue"), '<w:b w:val="true"/>')),
    p(r(t("u"), "<w:u/>") + r(t("usingle"), '<w:u w:val="single"/>') + r(t("unone"), '<w:u w:val="none"/>') + r(t("u0"), '<w:u w:val="0"/>')),
    p(r(t("va"), '<w:vertAlign w:val="superscript"/>') + r(t("vb"), '<w:vertAlign w:val="subscript"/>') + r(t("vc"), '<w:vertAlign w:val="baseline"/>') + r(t("vd"), '<w:vertAlign w:val="weird"/>')),
    p(r(t("hl"), '<w:highlight w:val="yellow"/>') + r(t("hn"), '<w:highlight w:val="none"/>') + r(t("he"), '<w:highlight w:val=""/>')),
    p(r(t("font"), '<w:rFonts w:ascii="Arial" w:hAnsi="Times"/>') + r(t("font2"), '<w:rFonts w:hAnsi="Times"/>')),
    p(r(t("style"), '<w:rStyle w:val="Strong"/>') + r(t("missing style"), '<w:rStyle w:val="NoSuchStyle"/>')),
    p(r(t("caps"), '<w:caps/><w:smallCaps w:val="1"/><w:strike/><w:i w:val="off"/>')),
    p(r(t("sz"), '<w:sz w:val="24"/>')),
    p(r("<w:tab/>" + t("a") + '<w:br/><w:br w:type="page"/><w:br w:type="column"/><w:br w:type="textWrapping"/><w:br w:type="other"/>' + "<w:noBreakHyphen/><w:softHyphen/>" + t("  spaced  "))),
    p(r(t("x") + "<w:lastRenderedPageBreak/><w:unknownThing/>" + t("y"))),
    p(r("<w:t>one</w:t><w:t/><w:t>two<!-- c -->three</w:t>")),
    p(r(t("&lt;&amp;&gt;&quot; é \U0001F600 \u2028"))),
    p(r(t("centered")), '<w:jc w:val="center"/>'),
    p(r(t("heading")), '<w:pStyle w:val="Heading1"/>'),
    p(r(t("unknown pstyle")), '<w:pStyle w:val="Nope"/>'),
    "<w:customXml>" + p(r(t("custom"))) + "</w:customXml>",
    p("<w:smartTag>" + r(t("smart")) + "</w:smartTag>"),
    p("<w:ins>" + r(t("inserted")) + "</w:ins><w:del>" + r("<w:delText>deleted</w:delText>") + "</w:del>"),
    p("<w:moveFrom>" + r(t("moved from")) + "</w:moveFrom><w:moveTo>" + r(t("moved to")) + "</w:moveTo>"),
    p('<w:bookmarkStart w:id="0" w:name="bm1"/>' + r(t("bookmarked")) + '<w:bookmarkEnd w:id="0"/><w:bookmarkStart w:id="1" w:name="_GoBack"/><w:bookmarkStart w:id="2"/>'),
    p(r(t("in run outside p"))),
    r(t("run directly in body")),
    t("text directly in body"),
]))

build("symbols", p(r(
    '<w:sym w:font="Symbol" w:char="F0B7"/>'
    '<w:sym w:font="Symbol" w:char="61"/>'
    '<w:sym w:font="Wingdings" w:char="F0FC"/>'
    '<w:sym w:font="Wingdings" w:char="FC"/>'
    '<w:sym w:font="Wingdings 2" w:char="F050"/>'
    '<w:sym w:font="Wingdings 3" w:char="0x41"/>'
    '<w:sym w:font="Webdings" w:char="f021"/>'
    '<w:sym w:font="Unknown" w:char="F041"/>'
    '<w:sym w:char="41"/>'
    '<w:sym w:font="Symbol" w:char=" 4_1 "/>'
    '<w:sym w:font="Symbol" w:char="F0"/>'
)))
build("symbol_nochar", p(r('<w:sym w:font="Symbol"/>')))
build("symbol_badhex", p(r('<w:sym w:font="Symbol" w:char="zz"/>')))
build("symbol_badrest", p(r('<w:sym w:font="Symbol" w:char="F0_1"/>')))

build("hyperlinks", "".join([
    p('<w:hyperlink r:id="rIdL1">' + r(t("external")) + "</w:hyperlink>"),
    p('<w:hyperlink r:id="rIdL2" w:anchor="frag">' + r(t("external with anchor")) + "</w:hyperlink>"),
    p('<w:hyperlink w:anchor="bm1" w:tgtFrame="_blank">' + r(t("internal")) + "</w:hyperlink>"),
    p('<w:hyperlink r:id="rIdL1" w:tgtFrame="">' + r(t("empty frame")) + "</w:hyperlink>"),
    p("<w:hyperlink>" + r(t("no target")) + "</w:hyperlink>"),
]), rels=rel("rIdL1", "hyperlink", "http://example.com/a?b=1&amp;c=2", True) + rel("rIdL2", "hyperlink", "http://example.com/x#old", True))
build("hyperlink_missing_rel", p('<w:hyperlink r:id="rIdNope">' + r(t("broken")) + "</w:hyperlink>"))


def field(instr, result, ffdata=""):
    begin = f'<w:fldChar w:fldCharType="begin">{ffdata}</w:fldChar>'
    return (r(begin) + r(f'<w:instrText xml:space="preserve">{instr}</w:instrText>') + r('<w:fldChar w:fldCharType="separate"/>')
            + r(t(result)) + r('<w:fldChar w:fldCharType="end"/>'))


build("fields", "".join([
    p(field(' HYPERLINK "http://example.com/q" ', "quoted")),
    p(field(' HYPERLINK \\l "anchor1" ', "anchored")),
    p(field("HYPERLINK http://example.com/unquoted \\o tip", "unquoted")),
    p(field('HYPERLINK  \\o "tip"', "two spaces then switch")),
    p(field('HYPERLINK \\o "tip"', "one space then switch")),
    p(field('HYPERLINK "unterminated', "unterminated")),
    p(field('HYPERLINK "a" more "b"', "two quotes")),
    p(field('HYPERLINK \\l  \\x', "anchor backtrack")),
    p(field(" PAGE ", "7")),
    p(field(' HYPERLINK "outer" ', "") + field(' HYPERLINK "inner" ', "nested")),
    p(r(t("before")) + r('<w:fldChar w:fldCharType="begin"/>') + r('<w:instrText> HYPERLINK "http://split.example/</w:instrText>')
      + r('<w:instrText>path" </w:instrText>') + r('<w:fldChar w:fldCharType="separate"/>') + r(t("split instr"))
      + r('<w:fldChar w:fldCharType="begin"/>') + r('<w:instrText> PAGE </w:instrText>') + r('<w:fldChar w:fldCharType="separate"/>') + r(t("inner page"))
      + r('<w:fldChar w:fldCharType="end"/>') + r(t("still linked")) + r('<w:fldChar w:fldCharType="end"/>') + r(t("after"))),
    p(r('<w:fldChar w:fldCharType="end"/>') + r('<w:fldChar w:fldCharType="separate"/>') + r(t("stray"))),
    p(field(" FORMCHECKBOX ", "", '<w:ffData><w:checkBox><w:default w:val="1"/></w:checkBox></w:ffData>')),
    p(field("FORMCHECKBOX", "", '<w:ffData><w:checkBox><w:default w:val="1"/><w:checked w:val="0"/></w:checkBox></w:ffData>')),
    p(field("FORMCHECKBOX", "", '<w:ffData><w:checkBox><w:checked/></w:checkBox></w:ffData>')),
    p(r('<w:fldChar w:fldCharType="begin"><w:ffData><w:checkBox><w:checked/></w:checkBox></w:ffData></w:fldChar>')
      + r("<w:instrText>FORMCHECKBOX</w:instrText>") + r('<w:fldChar w:fldCharType="end"/>')),
    p(r('<w:fldChar w:fldCharType="begin"/>') + r(f'<w:instrText>HYPERLINK "x"</w:instrText>') + r('<w:fldChar w:fldCharType="end"/>') + r(t("no separate"))),
    p(r('<w:fldChar w:fldCharType="begin"/><w:instrText>HYPERLINK "same run"</w:instrText><w:fldChar w:fldCharType="separate"/><w:t>in same run</w:t><w:fldChar w:fldCharType="end"/>')),
]))

build("sdt", "".join([
    "<w:sdt><w:sdtPr><w:alias w:val='x'/></w:sdtPr><w:sdtContent>" + p(r(t("plain sdt"))) + "</w:sdtContent></w:sdt>",
    p("<w:sdt><w:sdtPr><w14:checkbox><w14:checked w14:val=\"1\"/></w14:checkbox></w:sdtPr><w:sdtContent>" + r(t("☒")) + "</w:sdtContent></w:sdt>" + r(t(" checked"))),
    p("<w:sdt><w:sdtPr><w14:checkbox><w14:checked w14:val=\"0\"/></w14:checkbox></w:sdtPr><w:sdtContent>" + r("<w:t></w:t>") + r(t("☐")) + r(t("second")) + "</w:sdtContent></w:sdt>"),
    p("<w:sdt><w:sdtPr><w14:checkbox><w14:checked/></w14:checkbox></w:sdtPr><w:sdtContent>" + r("<w:tab/>") + "</w:sdtContent></w:sdt>"),
    p("<w:sdt><w:sdtPr><w14:checkbox></w14:checkbox></w:sdtPr><w:sdtContent></w:sdtContent></w:sdt>"),
    "<w:sdt><w:sdtPr><w14:checkbox><w14:checked w14:val=\"true\"/></w14:checkbox></w:sdtPr><w:sdtContent>" + p(r(t("block box"))) + p(r(t("next"))) + "</w:sdtContent></w:sdt>",
    "<w:sdt><w:sdtContent><w:sdt><w:sdtContent>" + p(r(t("nested sdt"))) + "</w:sdtContent></w:sdt></w:sdtContent></w:sdt>",
    p("<w:sdt><w:sdtPr/></w:sdt>"),
]))

build("deleted", "".join([
    p(r(t("deleted paragraph ")), '<w:rPr><w:del w:id="1" w:author="x"/></w:rPr>'),
    p(r(t("joined")), '<w:pStyle w:val="Heading1"/>'),
    p(r(t("del a")), '<w:rPr><w:del/></w:rPr>'),
    p(r(t("del b")), '<w:rPr><w:del/></w:rPr>'),
    "<w:tbl><w:tr><w:tc>" + p(r(t("cell"))) + "</w:tc></w:tr><w:tr><w:trPr><w:del/></w:trPr><w:tc>" + p(r(t("deleted row"))) + "</w:tc></w:tr></w:tbl>",
    p(r(t("after table"))),
    p(r(t("trailing deleted")), '<w:rPr><w:del/></w:rPr>'),
]))


def tc(text, tcpr=""):
    return f"<w:tc>{('<w:tcPr>' + tcpr + '</w:tcPr>') if tcpr else ''}{p(r(t(text)))}</w:tc>"


build("tables", "".join([
    "<w:tbl><w:tblPr><w:tblStyle w:val='TableGrid'/></w:tblPr><w:tblGrid/>"
    "<w:tr><w:trPr><w:tblHeader/></w:trPr>" + tc("h1", '<w:gridSpan w:val="2"/>') + tc("h3") + "</w:tr>"
    "<w:tr>" + tc("a", '<w:vMerge w:val="restart"/>') + tc("b") + tc("c", "<w:vMerge/>") + "</w:tr>"
    "<w:tr>" + tc("", '<w:vMerge w:val="continue"/>') + tc("e") + tc("f", '<w:vMerge w:val="continue"/>') + "</w:tr>"
    "<w:tr>" + tc("", "<w:vMerge/>") + tc("g", '<w:gridSpan w:val=" 2 "/>') + "</w:tr>"
    "</w:tbl>",
    "<w:tbl><w:tblPr><w:tblStyle w:val='Nope'/></w:tblPr><w:tr><w:tc>"
    "<w:tbl><w:tr>" + tc("nested", '<w:vMerge w:val="restart"/>') + "</w:tr><w:tr>" + tc("", "<w:vMerge/>") + "</w:tr></w:tbl>"
    + p(r(t("after nested"))) + "</w:tc></w:tr></w:tbl>",
    "<w:tbl><w:tr>" + tc("x") + "</w:tr><w:bookmarkStart w:id='3' w:name='in table'/><w:tr>" + tc("", "<w:vMerge/>") + "</w:tr></w:tbl>",
    "<w:tbl><w:tr>" + tc("y") + p(r(t("para in row"))) + "</w:tr><w:tr>" + tc("", "<w:vMerge/>") + "</w:tr></w:tbl>",
    "<w:tbl><w:tr>" + tc("z", '<w:gridSpan w:val="0"/>') + tc("", "<w:vMerge/>") + "</w:tr></w:tbl>",
    "<w:tbl><w:tr><w:sdt><w:sdtContent>" + tc("sdt cell") + "</w:sdtContent></w:sdt></w:tr><w:tr>" + tc("", "<w:vMerge/>") + "</w:tr></w:tbl>",
    "<w:tbl></w:tbl>",
    tc("cell outside table", "<w:vMerge/>"),
    "<w:tr>" + tc("row outside table") + "</w:tr>",
]))
build("table_bad_gridspan", "<w:tbl><w:tr>" + tc("x", '<w:gridSpan w:val="two"/>') + "</w:tr></w:tbl>")

NUMBERING = part("numbering", "".join([
    '<w:abstractNum w:abstractNumId="0"><w:lvl w:ilvl="0"><w:numFmt w:val="bullet"/></w:lvl><w:lvl w:ilvl="1"><w:numFmt w:val="decimal"/></w:lvl></w:abstractNum>',
    '<w:abstractNum w:abstractNumId="1"><w:lvl w:ilvl="0"><w:numFmt w:val="decimal"/><w:pStyle w:val="ListStyled"/></w:lvl></w:abstractNum>',
    '<w:abstractNum w:abstractNumId="2"><w:numStyleLink w:val="LinkedNumbering"/></w:abstractNum>',
    '<w:abstractNum w:abstractNumId="3"><w:lvl><w:numFmt w:val="bullet"/></w:lvl></w:abstractNum>',
    '<w:abstractNum w:abstractNumId="4"><w:numStyleLink w:val="Loop"/></w:abstractNum>',
    '<w:abstractNum w:abstractNumId="5"><w:lvl w:ilvl="0"><w:numFmt w:val="lowerLetter"/></w:lvl></w:abstractNum>',
    '<w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>',
    '<w:num w:numId="2"><w:abstractNumId w:val="1"/></w:num>',
    '<w:num w:numId="3"><w:abstractNumId w:val="2"/></w:num>',
    '<w:num w:numId="4"><w:abstractNumId w:val="3"/></w:num>',
    '<w:num w:numId="5"><w:abstractNumId w:val="4"/></w:num>',
    '<w:num w:numId="6"><w:abstractNumId w:val="5"/></w:num>',
    '<w:num w:numId="7"><w:abstractNumId w:val="99"/></w:num>',
]))
STYLES = part("styles", "".join([
    '<w:style w:type="paragraph" w:styleId="ListStyled"><w:name w:val="List Styled"/></w:style>',
    '<w:style w:type="paragraph" w:styleId="ListStyled"><w:name w:val="Duplicate"/></w:style>',
    '<w:style w:type="paragraph" w:styleId="NoName"/>',
    '<w:style w:type="character" w:styleId="Emph"><w:name w:val="Emphasis"/></w:style>',
    '<w:style w:type="table" w:styleId="Grid"><w:name w:val="Grid Table"/></w:style>',
    '<w:style w:type="numbering" w:styleId="LinkedNumbering"><w:pPr><w:numPr><w:numId w:val="6"/></w:numPr></w:pPr></w:style>',
    '<w:style w:type="numbering" w:styleId="Loop"><w:pPr><w:numPr><w:numId w:val="5"/></w:numPr></w:pPr></w:style>',
    '<w:style w:type="other" w:styleId="Other"/>',
]))


def numpr(num, lvl=None):
    return "<w:numPr>" + (f'<w:ilvl w:val="{lvl}"/>' if lvl is not None else "") + (f'<w:numId w:val="{num}"/>' if num is not None else "") + "</w:numPr>"


build("numbering", "".join([
    p(r(t("bullet 0")), numpr(1, 0)),
    p(r(t("decimal 1")), numpr(1, 1)),
    p(r(t("missing level")), numpr(1, 5)),
    p(r(t("styled list")), '<w:pStyle w:val="ListStyled"/>'),
    p(r(t("styled overridden")), '<w:pStyle w:val="ListStyled"/>' + numpr(1, 0)),
    p(r(t("linked")), numpr(3, 0)),
    p(r(t("no ilvl")), numpr(4)),
    p(r(t("loop")), numpr(5, 0)),
    p(r(t("no ilvl and style")), '<w:pStyle w:val="ListStyled"/>' + numpr(1)),
    p(r(t("unknown num")), numpr(42, 0)),
    p(r(t("unknown abstract")), numpr(7, 0)),
    p(r(t("ilvl only")), numpr(None, 0)),
    p(r(t("no name style")), '<w:pStyle w:val="NoName"/>'),
    p(r(t("char style"), '<w:rStyle w:val="Emph"/>')),
    "<w:tbl><w:tblPr><w:tblStyle w:val='Grid'/></w:tblPr><w:tr>" + tc("grid") + "</w:tr></w:tbl>",
]), parts={"word/numbering.xml": NUMBERING, "word/styles.xml": STYLES})

build("numbering_bad_link", p(r(t("x")), numpr(1, 0)), parts={
    "word/numbering.xml": part("numbering", '<w:abstractNum w:abstractNumId="0"><w:numStyleLink w:val="Missing"/></w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>'),
})
build("numbering_bad_num", p(r(t("x"))), parts={"word/numbering.xml": part("numbering", '<w:num w:numId="1"/>')})
build("styles_missing_type", p(r(t("x"))), parts={"word/styles.xml": part("styles", '<w:style w:styleId="A"/>')})
build("styles_missing_id", p(r(t("x"))), parts={"word/styles.xml": part("styles", '<w:style w:type="paragraph"/>')})

FOOTNOTES = part("footnotes", "".join([
    '<w:footnote w:type="separator" w:id="-1">' + p(r("<w:separator/>")) + "</w:footnote>",
    '<w:footnote w:type="continuationSeparator" w:id="0">' + p(r("<w:continuationSeparator/>")) + "</w:footnote>",
    '<w:footnote w:id="1">' + p(r("<w:footnoteRef/>") + r(t(" footnote one"))) + "</w:footnote>",
    '<w:footnote w:id="2">' + p(r(t("footnote two with image ")) + r('<w:drawing><wp:inline><wp:docPr id="1" name="p" descr="fn image"/><a:graphic><a:graphicData><pic:pic><pic:blipFill><a:blip r:embed="rIdFnImg"/></pic:blipFill></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing>')) + "</w:footnote>",
    '<w:footnote w:id="1">' + p(r(t("duplicate footnote one"))) + "</w:footnote>",
    '<w:footnote w:id="3" w:type="normal">' + p(r(t("third"))) + "</w:footnote>",
]))
ENDNOTES = part("endnotes", '<w:endnote w:id="1">' + p(r(t("endnote one"))) + "</w:endnote>")
COMMENTS = part("comments", "".join([
    '<w:comment w:id="0" w:author="  Jane  " w:initials=" JD ">' + p(r("<w:annotationRef/>") + r(t("comment zero"))) + "</w:comment>",
    '<w:comment w:id="1" w:author="   ">' + p(r(t("comment one"))) + "</w:comment>",
    '<w:comment w:id="2">' + p(r(t("deleted in comment")), "<w:rPr><w:del/></w:rPr>") + "</w:comment>",
    '<w:comment w:id="3">' + p(r(t("joined in next comment"))) + "</w:comment>",
]))
build("notes", "".join([
    p(r(t("text")) + r('<w:footnoteReference w:id="1"/>') + r('<w:endnoteReference w:id="1"/>') + r('<w:footnoteReference w:id="7"/>')),
    p('<w:commentRangeStart w:id="0"/>' + r(t("commented")) + '<w:commentRangeEnd w:id="0"/>' + r('<w:commentReference w:id="0"/>')),
]), rels=rel("rIdFn", "footnotes", "footnotes.xml") + rel("rIdEn", "endnotes", "endnotes.xml") + rel("rIdCm", "comments", "comments.xml"),
    parts={"word/footnotes.xml": FOOTNOTES, "word/endnotes.xml": ENDNOTES, "word/comments.xml": COMMENTS,
           "word/_rels/footnotes.xml.rels": '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + rel("rIdFnImg", "image", "media/fn.png") + "</Relationships>",
           "word/media/fn.png": PNG},
    ct='<Default Extension="png" ContentType="image/png"/>')
build("note_missing_id", p(r(t("x"))), parts={"word/footnotes.xml": part("footnotes", "<w:footnote>" + p(r(t("no id"))) + "</w:footnote>")})
build("noteref_missing_id", p(r("<w:footnoteReference/>")))
build("comment_missing_id", p(r(t("x"))), parts={"word/comments.xml": part("comments", "<w:comment>" + p(r(t("no id"))) + "</w:comment>")})


def inline(rid, docpr='descr="alt text"', kind="inline", attr="r:embed", hlink=""):
    return (f'<w:drawing><wp:{kind}><wp:docPr id="1" name="Picture" {docpr}>{hlink}</wp:docPr><a:graphic><a:graphicData>'
            f'<pic:pic><pic:blipFill><a:blip {attr}="{rid}"/></pic:blipFill></pic:pic></a:graphicData></a:graphic></wp:{kind}></w:drawing>')


build("images", "".join([
    p(r(inline("rIdI1"))),
    p(r(inline("rIdI1", 'descr="  " title="the title"'))),
    p(r(inline("rIdI2", 'title="gif title"', kind="anchor"))),
    p(r(inline("rIdI3", ""))),
    p(r(inline("rIdI4", 'descr="bmp"'))),
    p(r(inline("rIdI5", 'descr="unknown ext"'))),
    p(r(inline("rIdI6", 'descr="missing part"'))),
    p(r(inline("rIdI7", 'descr="linked"', attr="r:link"))),
    p(r(inline("rIdI1", 'descr="clickable"', hlink='<a:hlinkClick r:id="rIdL1"/>'))),
    p(r(inline("rIdI1", 'descr="empty click"', hlink='<a:hlinkClick r:id=""/>'))),
    p(r(inline("rIdI8", 'descr="absolute target"'))),
    p(r('<w:drawing><wp:inline><wp:docPr id="1" name="x"/><a:graphic><a:graphicData><pic:pic><pic:blipFill><a:blip/></pic:blipFill></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing>')),
    p(r('<w:drawing><wp:inline><wp:docPr id="1" name="two" descr="two blips"/><a:graphic><a:graphicData><pic:pic><pic:blipFill><a:blip r:embed="rIdI1"/><a:blip r:embed="rIdI2"/></pic:blipFill></pic:pic>'
        '<pic:pic><pic:blipFill><a:blip r:embed="rIdI1"/></pic:blipFill></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing>')),
    p(r('<w:pict><v:shape><v:imagedata r:id="rIdI1" o:title="vml title"/></v:shape></w:pict>')),
    p(r('<w:pict><v:shape><v:imagedata o:title="no rid"/></v:shape></w:pict>')),
    p(r('<w:object><v:shape><v:imagedata r:id="rIdI2"/></v:shape></w:object>')),
]), rels="".join([
    rel("rIdI1", "image", "media/image1.png"), rel("rIdI2", "image", "media/image2.gif"), rel("rIdI3", "image", "media/image3.jpeg"),
    rel("rIdI4", "image", "media/image4.BMP"), rel("rIdI5", "image", "media/image5.xyz"), rel("rIdI6", "image", "media/nothere.png"),
    rel("rIdI7", "image", "file:///tmp/linked.png", True), rel("rIdL1", "hyperlink", "http://example.com/click", True),
    rel("rIdI8", "image", "/media/abs.png"),
]), parts={"word/media/image1.png": PNG, "word/media/image2.gif": GIF, "word/media/image3.jpeg": PNG, "word/media/image4.BMP": PNG,
           "word/media/image5.xyz": PNG, "media/abs.png": PNG},
    ct='<Default Extension="png" ContentType="image/png"/><Override PartName="/word/media/image2.gif" ContentType="image/x-gif-override"/>')
build("image_missing_rel", p(r(inline("rIdNope"))))

TEXTBOX = (
    '<mc:AlternateContent><mc:Choice Requires="wps">' + r('<w:t>choice text</w:t>') + '</mc:Choice>'
    '<mc:Fallback>' + r('<w:pict><v:shape><v:textbox><w:txbxContent>' + p(r(t("textbox paragraph"))) + p(r(t("second textbox para"))) + '</w:txbxContent></v:textbox></v:shape></w:pict>') + '</mc:Fallback></mc:AlternateContent>'
)
build("textboxes", "".join([
    p(r(t("before box")) + TEXTBOX + r(t("after box"))),
    p(r('<w:pict><v:group><v:rect><v:textbox><w:txbxContent>' + p(r(t("rect box"))) + '</w:txbxContent></v:textbox></v:rect><v:roundrect><v:textbox><w:txbxContent>' + p(r(t("round"))) + '</w:txbxContent></v:textbox></v:roundrect></v:group><v:shapetype/><v:shadow/></w:pict>')),
    r('<w:pict><v:shape><v:textbox><w:txbxContent>' + p(r(t("pict outside paragraph"))) + '</w:txbxContent></v:textbox></v:shape></w:pict>'),
    "<w:tbl><w:tr><w:tc>" + p(r(t("cell")) + r('<w:pict><v:shape><v:textbox><w:txbxContent>' + p(r(t("box in cell"))) + '</w:txbxContent></v:textbox></v:shape></w:pict>')) + "</w:tc></w:tr></w:tbl>",
    '<mc:AlternateContent><mc:Choice Requires="x">' + p(r(t("block choice"))) + '</mc:Choice><mc:Fallback>' + p(r(t("block fallback"))) + '<mc:AlternateContent><mc:Fallback>' + p(r(t("nested fallback"))) + '</mc:Fallback></mc:AlternateContent></mc:Fallback></mc:AlternateContent>',
    '<mc:AlternateContent><mc:Choice Requires="x">' + p(r(t("choice only"))) + '</mc:Choice></mc:AlternateContent>',
    p(r(t("styled through alternate")), '<mc:AlternateContent><mc:Fallback><w:pStyle w:val="Heading1"/></mc:Fallback></mc:AlternateContent><w:jc w:val="right"/>'),
]))

# Relationship lookups and fallbacks.
build("rels_custom_paths", "", doc=True, parts={
    "_rels/.rels": '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   + rel("r1", "officeDocument", "/custom/main.xml") + "</Relationships>",
    "custom/main.xml": ROOT_OPEN + "<w:body>" + p(r(t("custom main")) + r('<w:footnoteReference w:id="1"/>'), '<w:pStyle w:val="MyStyle"/>') + "</w:body></w:document>",
    "custom/_rels/main.xml.rels": '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                                  + rel("s1", "styles", "missing.xml") + rel("s2", "styles", "sty.xml") + rel("f1", "footnotes", "../notes/fn.xml") + "</Relationships>",
    "custom/sty.xml": part("styles", '<w:style w:type="paragraph" w:styleId="MyStyle"><w:name w:val="My Style"/></w:style>'),
    "notes/fn.xml": part("footnotes", '<w:footnote w:id="1">' + p(r(t("relative footnote"))) + "</w:footnote>"),
}, remove=("word/document.xml", "word/_rels/document.xml.rels"))
build("rels_fallback", "", doc=True, parts={
    "_rels/.rels": '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   + rel("r1", "officeDocument", "nothere.xml") + "</Relationships>",
    "word/document.xml": ROOT_OPEN + "<w:body>" + p(r(t("fallback main")), '<w:pStyle w:val="Heading1"/>') + "</w:body></w:document>",
})
build("no_main_document", "", doc=True, remove=("word/document.xml",))
build("no_body", "", raw_document=ROOT_OPEN + "</w:document>")
build("no_root_rels", p(r(t("no package rels"))), remove=("_rels/.rels", "[Content_Types].xml"))
build("bad_rels", p(r(t("x"))), parts={"word/_rels/document.xml.rels": '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="a" Type="t"/></Relationships>'})
build("bad_content_types", p(r('<w:pict><v:imagedata xmlns:v="urn:schemas-microsoft-com:vml" r:id="rIdI1"/></w:pict>')), rels=rel("rIdI1", "image", "media/image1.png"), parts={"[Content_Types].xml": '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default ContentType="x"/></Types>'})
build("strict", "", raw_document=(
    '<?xml version="1.0"?><w:document xmlns:w="http://purl.oclc.org/ooxml/wordprocessingml/main" xmlns:r="http://purl.oclc.org/ooxml/officeDocument/relationships">'
    "<w:body><w:p><w:pPr><w:pStyle w:val='Heading1'/></w:pPr><w:r><w:rPr><w:b/></w:rPr><w:t>strict text</w:t></w:r></w:p>"
    "<w:p><w:hyperlink r:id='rIdL1'><w:r><w:t>strict link</w:t></w:r></w:hyperlink></w:p></w:body></w:document>"),
    rels=rel("rIdL1", "hyperlink", "http://strict.example/", True))
build("default_namespace", "", raw_document=(
    f'<?xml version="1.0"?><document xmlns="{W}"><body><p><r><t>default ns</t></r></p><x:p xmlns:x="{W}"><x:r><x:t>prefixed</x:t></x:r></x:p></body></document>'))
build("unknown_namespace_attr", "", raw_document=(
    f'<?xml version="1.0"?><w:document xmlns:w="{W}" xmlns:q="urn:q"><w:body><w:p q:x="1"><w:r><w:t q:y="2">ns attrs</w:t></w:r></w:p><q:p><w:r><w:t>unknown element</w:t></w:r></q:p></w:body></w:document>'))
build("style_map", p(r(t("with style map"))), parts={"mammoth/style-map": "p[style-name='Heading 1'] => h2\né"})
build("style_map_bad_utf8", p(r(t("bad style map"))), parts={"mammoth/style-map": b"ok\xe2\x82"})
build("style_map_bad_utf8_2", p(r(t("bad style map"))), parts={"mammoth/style-map": b"\xf0\x90\x28x"})
build("xml_bom", "", raw_document=b"\xef\xbb\xbf" + (ROOT_OPEN + "<w:body>" + p(r(t("bom"))) + "</w:body></w:document>").encode())
build("pi_and_comments", "", raw_document=(
    ROOT_OPEN + "<w:body><!-- comment --><?pi x?>" + p(r(t("a") + "<!--x-->")) + "</w:body></w:document>"))
build("alternate_root", "", raw_document=(
    '<?xml version="1.0"?><mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006"><mc:Fallback>'
    f'<w:document xmlns:w="{W}"><w:body><w:p><w:r><w:t>root fallback</w:t></w:r></w:p></w:body></w:document></mc:Fallback></mc:AlternateContent>'))


def nested(depth, tag="w:ins"):
    return f"<{tag}>" * depth + r(t(f"depth {depth}")) + f"</{tag}>" * depth


for depth in (50, 100, 150, 200, 250, 300):
    build(f"deep_ins_{depth}", p(nested(depth)))
for depth in (100, 150, 200, 250, 300, 400, 470, 480, 490, 500):
    build(f"deep_unknown_{depth}", p(nested(depth, "w:unknownWrapper")))
build("whitespace_normalization", "", raw_document=(
    ROOT_OPEN + "<w:body>" + p(r(t("a\r\nb\rc\n d\te")) + r(inline("rIdI1", 'descr="line1\nline2\r\nline3\rx\ty&#10;z&#9;w"'))) + p(r(t("x")), '<w:pStyle w:val="Heading\n1"/>')
    + "<!-- a ' quote -->" + p(r("<w:t><![CDATA[cdata\r\n'\"]]></w:t>")) + "</w:body></w:document>").encode(),
    rels=rel("rIdI1", "image", "media/image1.png"), parts={"word/media/image1.png": PNG})

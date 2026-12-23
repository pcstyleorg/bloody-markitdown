"""Writes the OpenDocument files next to it: small ones, with what the converter treats apart."""
import os
import struct
import zipfile
import zlib

NS = " ".join(
    f'xmlns:{p}="urn:oasis:names:tc:opendocument:xmlns:{n}:1.0"'
    for p, n in dict(office="office", text="text", table="table", style="style", draw="drawing", number="datastyle",
                     fo="xsl-fo-compatible", svg="svg-compatible", presentation="presentation", chart="chart").items()
) + ' xmlns:xlink="http://www.w3.org/1999/xlink" xmlns:dc="http://purl.org/dc/elements/1.1/"'
MIME = "application/vnd.oasis.opendocument."
PNG = b"\x89PNG\r\n\x1a\n" + b"".join(
    struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    for t, d in [(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 0, 0, 0, 0)), (b"IDAT", zlib.compress(b"\0\0")), (b"IEND", b"")])


def content(styles, kind, body):
    return (f'<?xml version="1.0" encoding="UTF-8"?><office:document-content {NS} office:version="1.3">'
            f"<office:automatic-styles>{styles}</office:automatic-styles><office:body><office:{kind}>{body}</office:{kind}></office:body></office:document-content>")


def write(name, mimetype, members, entries="", with_mimetype=True):
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), name)
    # LibreOffice opens only documents that list every member.
    entries += "".join(f'<manifest:file-entry manifest:full-path="{m}" manifest:media-type="{"image/png" if m.endswith(".png") else "text/xml"}"/>' for m in members if f'"{m}"' not in entries)
    manifest = (f'<manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" manifest:version="1.3"><manifest:file-entry manifest:full-path="/" manifest:version="1.3" manifest:media-type="{mimetype}"/>'
                f"{entries}</manifest:manifest>")
    with zipfile.ZipFile(path, "w") as z:
        def put(member, data, how=zipfile.ZIP_DEFLATED):
            z.writestr(zipfile.ZipInfo(member), data, how)
        if with_mimetype:
            put("mimetype", mimetype, zipfile.ZIP_STORED)
        for member, data in members.items():
            put(member, data)
        put("META-INF/manifest.xml", manifest)


STYLES = f"""<office:document-styles {NS}><office:styles>
<style:style style:name="Heading_20_2" style:display-name="Heading 2" style:family="paragraph"/>
<style:style style:name="Strong_20_Emphasis" style:display-name="Strong Emphasis" style:family="text"><style:text-properties fo:font-weight="bold"/></style:style>
<text:list-style style:name="Num"><text:list-level-style-number text:level="1" style:num-format="1"/><text:list-level-style-bullet text:level="2" text:bullet-char="-"/></text:list-style>
</office:styles></office:document-styles>"""

TEXT = content(
    """<style:style style:name="B" style:family="text"><style:text-properties fo:font-weight="bold"/></style:style>
<style:style style:name="I" style:family="text"><style:text-properties fo:font-style="italic"/></style:style>
<style:style style:name="S" style:family="text"><style:text-properties style:text-line-through-style="solid"/></style:style>
<style:style style:name="P1" style:family="paragraph" style:parent-style-name="Heading_20_2"/>""",
    "text",
    """<text:tracked-changes><text:changed-region text:id="c1"><text:deletion><text:p>DELETED</text:p></text:deletion></text:changed-region></text:tracked-changes>
<text:h text:outline-level="1">Title</text:h>
<text:p text:style-name="P1">By style</text:p>
<text:p>Some
   <text:span text:style-name="B">bold <text:span text:style-name="I">both</text:span></text:span>, <text:span text:style-name="S">struck</text:span>, <text:span text:style-name="Strong_20_Emphasis">strong</text:span>:<text:s text:c="3"/>a<text:tab/>tab<text:line-break/>next <text:change text:change-id="c1"/>line.</text:p>
<text:p>A <text:a xlink:href="https://example.org/a?b=1&amp;c=2">link</text:a><office:annotation><dc:creator>X</dc:creator><text:p>COMMENT</text:p></office:annotation>, a note<text:note text:note-class="footnote"><text:note-citation>1</text:note-citation><text:note-body><text:p>The <text:span text:style-name="I">note</text:span>.</text:p></text:note-body></text:note><text:hidden-text text:is-hidden="true" text:string-value="HIDDEN">HIDDEN</text:hidden-text> and an end<text:note text:note-class="endnote"><text:note-citation>i</text:note-citation><text:note-body><text:p>End.</text:p></text:note-body></text:note>.</text:p>
<text:p>HIDDEN<text:hidden-paragraph text:is-hidden="true"/></text:p>
<text:section text:display="none"><text:p>HIDDEN</text:p></text:section>
<text:list text:style-name="Num"><text:list-item><text:p>one</text:p><text:list><text:list-item><text:p>inner</text:p></text:list-item></text:list></text:list-item><text:list-item><text:p>two</text:p></text:list-item></text:list>
<table:table><table:table-column table:number-columns-repeated="3"/><table:table-header-rows><table:table-row><table:table-cell table:number-columns-spanned="2"><text:p>wide</text:p></table:table-cell><table:covered-table-cell/><table:table-cell><text:p>h</text:p></table:table-cell></table:table-row></table:table-header-rows>
<table:table-row table:number-rows-repeated="2"><table:table-cell table:number-columns-repeated="2"><text:p>x|y</text:p></table:table-cell><table:table-cell><text:p>1</text:p><text:p>2</text:p></table:table-cell></table:table-row></table:table>
<text:p>A picture <draw:frame><draw:image xlink:href="Pictures/a.png"/><svg:desc>one dot</svg:desc></draw:frame><draw:frame><draw:text-box><text:p>In a box</text:p></draw:text-box></draw:frame>.</text:p>""")


def cell(kind, value, text, more=""):
    name = {"boolean": "boolean-value", "date": "date-value", "time": "time-value"}.get(kind, "value")
    return f'<table:table-cell office:value-type="{kind}" office:{name}="{value}"{more}><text:p>{text}</text:p></table:table-cell>'


def words(*texts):
    return "".join(f'<table:table-cell office:value-type="string"><text:p>{t}</text:p></table:table-cell>' for t in texts)


SHEET = content(
    """<number:time-style style:name="N1" number:truncate-on-overflow="false"/><style:style style:name="long" style:family="table-cell" style:data-style-name="N1"/>""",
    "spreadsheet",
    '<table:table table:name="Values"><table:table-column table:number-columns-repeated="16384"/>'
    f'<table:table-row>{words("kind", "value", "more")}<table:table-cell table:number-columns-repeated="16381"/></table:table-row>'
    f'<table:table-row>{words("number")}{cell("float", "1.5", "1,5")}{cell("float", "12", "12.00")}</table:table-row>'
    f'<table:table-row>{words("percent")}{cell("percentage", "0.25", "25%")}{cell("currency", "3", "3 €")}</table:table-row>'
    f'<table:table-row>{words("boolean")}{cell("boolean", "true", "TRUE")}{cell("date", "2024-02-29", "29/02/24")}</table:table-row>'
    f'<table:table-row>{words("time")}{cell("date", "2024-02-29T13:14:15", "x")}{cell("time", "PT13H14M15S", "13:14:15")}</table:table-row>'
    f'<table:table-row>{words("long time")}{cell("time", "PT36H00M00S", "36:00:00", """ table:style-name="long" """)}{cell("time", "PT36H00M00S", "12:00:00")}</table:table-row>'
    f'<table:table-row>{words("error")}{cell("float", "0", "#DIV/0!", """ table:formula="of:=1/0" """)}{words("a  b<text:line-break/>c")}</table:table-row>'
    f'<table:table-row table:number-rows-repeated="2">{words("twice")}<table:table-cell/>{words("z")}</table:table-row>'
    f'<table:table-row>{words("merged")}<table:covered-table-cell/><table:table-cell><office:annotation><text:p>COMMENT</text:p></office:annotation></table:table-cell></table:table-row>'
    '<table:table-row table:number-rows-repeated="1048566"><table:table-cell table:number-columns-repeated="16384"/></table:table-row></table:table>'
    '<table:table table:name="Empty"><table:table-row table:number-rows-repeated="1048576"><table:table-cell table:number-columns-repeated="16384"/></table:table-row></table:table>')

CHART = (f'<office:document-content {NS}><office:body><office:chart><chart:chart chart:class="chart:bar"><chart:title><text:p>Sales</text:p></chart:title><table:table table:name="local-table">'
         f'<table:table-header-rows><table:table-row><table:table-cell/>{words("A", "B")}</table:table-row></table:table-header-rows>'
         f'<table:table-rows><table:table-row>{words("Q1")}{cell("float", "1", "1")}{cell("float", "NaN", "")}</table:table-row></table:table-rows></table:table></chart:chart></office:chart></office:body></office:document-content>')


def frame(name, x, y, inside, more=""):
    return f'<draw:frame draw:name="{name}" svg:x="{x}cm" svg:y="{y}cm" svg:width="9cm" svg:height="1cm"{more}>{inside}</draw:frame>'


# The first slide shows its footer and its number, and the second has a footer that it does not show.
MASTER = (f'<office:document-styles {NS} office:version="1.3"><office:automatic-styles><style:page-layout style:name="PM1"><style:page-layout-properties fo:page-width="28cm" fo:page-height="21cm"/></style:page-layout></office:automatic-styles>'
          '<office:master-styles><style:master-page style:name="M" style:page-layout-name="PM1">'
          + frame("num", 20, 19, "<draw:text-box><text:p>No. <text:page-number>&lt;number&gt;</text:page-number></text:p></draw:text-box>", ' presentation:class="page-number"')
          + frame("foot", 10, 19, "<draw:text-box><text:p><presentation:footer/></text:p></draw:text-box>", ' presentation:class="footer"')
          + frame("date", 1, 19, "<draw:text-box><text:p><presentation:date-time/></text:p></draw:text-box>", ' presentation:class="date-time"')
          + "</style:master-page></office:master-styles></office:document-styles>")

SLIDES = content(
    '<style:style style:name="dp1" style:family="drawing-page"><style:drawing-page-properties presentation:display-footer="true" presentation:display-page-number="true" presentation:display-date-time="false"/></style:style>'
    '<style:style style:name="dp2" style:family="drawing-page"><style:drawing-page-properties presentation:display-footer="false" presentation:display-page-number="false" presentation:display-date-time="false"/></style:style>',
    "presentation",
    '<presentation:footer-decl presentation:name="ftr1">The footer</presentation:footer-decl><presentation:date-time-decl presentation:name="dtd1" presentation:source="fixed">HIDDEN</presentation:date-time-decl>'
    '<draw:page draw:name="page1" draw:style-name="dp1" draw:master-page-name="M" presentation:use-footer-name="ftr1" presentation:use-date-time-name="dtd1">'
    + frame("Body", 1, 5, '<draw:text-box><text:list><text:list-item><text:p>first</text:p><text:list><text:list-item><text:p>second<text:line-break/>line</text:p></text:list-item></text:list></text:list-item></text:list></draw:text-box>', ' presentation:class="outline"')
    + frame("Title 1", 1, 1, "<draw:text-box><text:p>The title</text:p></draw:text-box>", ' presentation:class="title"')
    + frame("Picture 4", 1, 9, '<draw:image xlink:href="Pictures/a.png"/><svg:desc>a [dot]</svg:desc>')
    + '<draw:g><draw:custom-shape svg:x="1cm" svg:y="8cm" svg:width="9cm" svg:height="1cm"><text:p>in a group</text:p><draw:enhanced-geometry svg:viewBox="0 0 21600 21600" draw:type="rectangle" draw:enhanced-path="M 0 0 L 21600 0 21600 21600 0 21600 0 0 Z N"/></draw:custom-shape></draw:g><draw:line svg:x1="1cm" svg:y1="1cm" svg:x2="2cm" svg:y2="2cm"/>'
    + '<presentation:notes><draw:page-thumbnail/>' + frame("n", 1, 1, "<draw:text-box><text:p>Say <text:page-number>&lt;number&gt;</text:page-number>.</text:p></draw:text-box>", ' presentation:class="notes"')
    + "</presentation:notes></draw:page>"
    '<draw:page draw:name="page2" draw:style-name="dp2" draw:master-page-name="M" presentation:use-footer-name="ftr1">'
    + frame("T", 1, 1, "<draw:text-box><text:p>Click to add</text:p></draw:text-box>", ' presentation:class="title" presentation:placeholder="true"')
    + frame("Table", 1, 2, f'<table:table><table:table-row>{words("a", "&lt;b&gt;")}</table:table-row><table:table-row>{words("1")}<table:covered-table-cell/></table:table-row></table:table>')
    + frame("Chart", 1, 3, '<draw:object xlink:href="./Object 1"/><draw:image xlink:href="./ObjectReplacements/Object 1"/>')
    + "</draw:page>")

if __name__ == "__main__":
    write("text.odt", MIME + "text", {"content.xml": TEXT, "styles.xml": STYLES, "Pictures/a.png": PNG})
    write("sheet.ods", MIME + "spreadsheet", {"content.xml": SHEET})
    write("slides.odp", MIME + "presentation", {"content.xml": SLIDES, "styles.xml": MASTER, "Object 1/content.xml": CHART, "Pictures/a.png": PNG},
          f'<manifest:file-entry manifest:full-path="Object 1/" manifest:media-type="{MIME}chart"/>')
    small = content("", "text", "<text:p>From a template</text:p>")
    write("no_mimetype.ott", MIME + "text-template", {"content.xml": small}, with_mimetype=False)
    write("encrypted.odt", MIME + "text", {"content.xml": b"\x8f\x12\x00garbage"},
          '<manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml" manifest:size="9"><manifest:encryption-data/></manifest:file-entry>')

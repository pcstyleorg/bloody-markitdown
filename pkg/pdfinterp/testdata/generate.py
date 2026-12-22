"""Writes the PDFs of this directory and what pdfminer.six 20260107 makes of them.

Run it with the original's virtual environment: python pkg/pdfinterp/testdata/generate.py

`<name>.pdf.items` has a line for each item, in drawing order, with fields separated by tabs and
the numbers inside a field by spaces. Backslash, tab, LF and CR are escaped. `-` is None.

    page    number  rotate  bbox  mediabox  cropbox
    char    bbox  text  fontname  size  adv  upright  matrix  vertical  mcid  tag  ncs  stroking  nonstroking
    line    bbox  points  linewidth  stroke  fill  evenodd  stroking  nonstroking  mcid  tag
    image   bbox  name  width  height  mcid  tag  stream-length
    figure  bbox  name  matrix        (its children follow, then `end`)
    error   page-number  exception  message

`rect` and `curve` are like `line`. A pattern is written `/name` in place of a color.
"""

import logging
import pathlib

from pdfminer.layout import LTChar, LTCurve, LTImage, LTLine, LTRect
from pdfminer.pdfdocument import PDFDocument
from pdfminer.pdfinterp import PDFPageInterpreter, PDFResourceManager
from pdfminer.pdfpage import PDFPage
from pdfminer.pdfparser import PDFParser
from pdfminer.pdftypes import resolve1
from pdfplumber.page import PDFPageAggregatorWithMarkedContent

HERE = pathlib.Path(__file__).parent
VERTICAL_FONTS = {"CidV"}

FONTS = {
    # A standard font, one with widths of its own, and horizontal and vertical fonts of character ids.
    "F1": "<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>",
    "F3": "<</Type/Font/Subtype/TrueType/BaseFont/Odd/FirstChar 32/Widths[250 300.5 400 500 600]/FontDescriptor<</FontName/Odd"
    "/Ascent 905/Descent -212/MissingWidth 333>>/Encoding<</Differences[33/g123/nosuchglyph/A/Euro]>>>>",
    "F4": "<</Type/Font/Subtype/Type0/BaseFont/CidH/Encoding/Identity-H/DescendantFonts[<</Subtype/CIDFontType2/BaseFont/CidH"
    "/CIDSystemInfo<</Registry(Adobe)/Ordering(Identity)>>/DW 750/W[32[250 260 270]65 70 640]/FontDescriptor<</FontName/CidH/Descent 120>>>>]>>",
    "F5": "<</Type/Font/Subtype/Type0/BaseFont/CidV/Encoding/Identity-V/DescendantFonts[<</Subtype/CIDFontType0/BaseFont/CidV"
    "/CIDSystemInfo<</Registry(Adobe)/Ordering(Identity)>>/DW2[870 -990]/W2[65[-900 450 800 -800 400 700]]/FontDescriptor<</FontName/CidV>>>>]>>",
}


class Pdf:
    def __init__(self):
        self.objects = ["<</Type/Catalog/Pages 2 0 R>>", ""]
        self.pages = []
        self.fonts = "/Font<<" + "".join(f"/{k} {self.add(v)} 0 R" for k, v in FONTS.items()) + ">>"

    def add(self, body):
        self.objects.append(body)
        return len(self.objects)

    def stream(self, data, entries=""):
        return self.add(f"<<{entries}/Length {len(data)}>>stream\n{data}\nendstream")

    def form(self, data, entries="/BBox[0 0 100 50]"):
        return self.stream(data, "/Type/XObject/Subtype/Form" + entries)

    def page(self, contents, resources="", entries=""):
        ids = " ".join(f"{self.stream(c) if isinstance(c, str) else c} 0 R" for c in (contents if isinstance(contents, list) else [contents]))
        self.pages.append(self.add(f"<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]{entries}/Resources<<{self.fonts}{resources}>>/Contents[{ids}]>>"))

    def save(self, name):
        self.objects[1] = f"<</Type/Pages/Count {len(self.pages)}/Kids[{' '.join(f'{p} 0 R' for p in self.pages)}]>>"
        out, offsets = b"%PDF-1.7\n", []
        for i, body in enumerate(self.objects, 1):
            offsets.append(len(out))
            out += f"{i} 0 obj\n{body}\nendobj\n".encode("latin-1")
        table = "".join(f"{o:010} 00000 n \n" for o in offsets)
        out += f"xref\n0 {len(offsets) + 1}\n0000000000 65535 f \n{table}trailer\n<</Size {len(offsets) + 1}/Root 1 0 R>>\nstartxref\n{len(out)}\n%%EOF\n".encode()
        (HERE / f"{name}.pdf").write_bytes(out)
        (HERE / f"{name}.pdf.items").write_text("\n".join(dump(HERE / f"{name}.pdf")) + "\n", "utf-8")


def pages(name, *contents, **options):
    pdf = Pdf()
    for c in contents:
        pdf.page(c, **options)
    pdf.save(name)


def esc(s):
    return str(s).replace("\\", "\\\\").replace("\t", "\\t").replace("\n", "\\n").replace("\r", "\\r")


def nums(xs):
    return " ".join(map(repr, xs))


def color(c):
    return "/" + esc(c) if isinstance(c, str) else nums(c if isinstance(c, tuple) else (c,))


def rows(item):
    marks = [str(item.mcid) if type(getattr(item, "mcid", None)) is int else "-", "-" if getattr(item, "tag", None) is None else esc(item.tag)]
    if isinstance(item, LTChar):
        gs = item.graphicstate
        row = ["char", nums(item.bbox), esc(item.get_text()), esc(item.fontname), item.size, item.adv, int(item.upright), nums(item.matrix),
               int(item.fontname in VERTICAL_FONTS), *marks, item.ncs.name, color(gs.scolor), color(gs.ncolor)]
    elif isinstance(item, LTCurve):
        kind = "line" if isinstance(item, LTLine) else "rect" if isinstance(item, LTRect) else "curve"
        row = [kind, nums(item.bbox), " ".join(f"{x!r},{y!r}" for x, y in item.pts), item.linewidth, int(item.stroke), int(item.fill),
               int(item.evenodd), color(item.stroking_color), color(item.non_stroking_color), *marks]
    elif isinstance(item, LTImage):
        size = [v if isinstance(v, (int, float)) else "?" for v in map(resolve1, item.srcsize)]
        name = "inline" if len(item.name) > 9 else item.name
        row = ["image", nums(item.bbox), name, *size, *marks, len(item.stream.rawdata)]
    else:
        name = "inline" if len(item.name) > 9 else item.name
        return ["\t".join(["figure", nums(item.bbox), name, nums(item.matrix)]), *(r for child in item for r in rows(child)), "end"]
    return ["\t".join(map(str, row))]


def dump(path):
    out, manager = [], PDFResourceManager()
    with path.open("rb") as f:
        for number, page in enumerate(PDFPage.create_pages(PDFDocument(PDFParser(f))), 1):
            device = PDFPageAggregatorWithMarkedContent(manager, pageno=number, laparams=None)
            try:
                PDFPageInterpreter(manager, device).process_page(page)
            except Exception as e:
                out.append(f"error\t{number}\t{type(e).__name__}\t{esc(e)}")
                continue
            result = device.get_result()
            out.append("\t".join(["page", str(number), str(page.rotate), nums(result.bbox), nums(page.mediabox), nums(page.cropbox)]))
            out += [r for item in result for r in rows(item)] + ["endpage"]
    return out


def text():
    pages("text",
          "BT /F1 12 Tf 1.5 Tc 3.3 Tw 80 Tz 72 700 Td [(H ) -120 ( i) 33.3 (x)] TJ (a b) Tj ET",
          "BT /F1 10 Tf 12 TL 72 700 Td (a) Tj T* (b) Tj (c) ' 4 1 (d e) \" 0 -20 TD (f) Tj T* 5.5 Ts (g) Tj ET BT (h) Tj ET",
          "q 2 0.1 0 3 10 20 cm BT 0.9 0.1 -0.1 0.9 100 500 Tm /F1 11.3 Tf (sk) Tj 0 1 -1 0 30 30 Tm (v) Tj ET Q BT /F1 -12 Tf -50 Tz (nn) Tj ET",
          "BT /F3 14 Tf 72 600 Td (!\"#$ %) Tj /F4 12 Tf 2 Tc 9 Tw <0020002100410046> Tj ET",
          "BT /F5 9.7 Tf 300 700 Td 1.5 Tc 7 Tw 3 Ts [<00410042> 200 <00200043>] TJ 50 Tz <0043> Tj ET",
          "(no font) Tj BT 10 10 Td /Nope 9 Tf (ab) Tj /F1 (x) Tf (keeps size) Tj ET")


def paths():
    pages("paths",
          "1.5 w 10 10 m 100 10 l S 10 20 m 100 30 l h S 10 10 100 50 re B 1 0 0 RG 0 1 0 rg 10 10 -5 -5 re b*",
          "10 10 m 20 10 l 20 20 l 10 20 l 10 10 l f 10 10 m 20 10 l 20 20 l 10 20 l 10 10 l h f* 10 10 m 20 10 l 20 20 l 10 20 l f 10 10 m 20 10 l 20 20 l 12 20 l h S",
          "10 10 m 20 20 30 20 40 10 c S 10 10 m 20 20 40 10 v S 10 10 m 20 20 40 10 y s 10 10 m S 10 10 m h S",
          "10 10 m 20 20 m 30 30 l S 10 10 m 20 10 l 50 50 m 60 60 l 70 70 l h 1 1 5 5 re 9 9 m B 1 1 m 2 2 m S",
          "10 10 l S 20 20 m 10 10 l F 30 30 l S 10 10 m 20 20 l n 5 5 m 6 6 l W n 1 1 m 3 3 l 1 1 l h S 99999999999 5 m -9 7 l S",
          "q 0.7 0.7 -0.7 0.7 100 100 cm 3 w 0 0 50 20 re S Q 2.5 w q 0 2 -2 0 0 0 cm 1.1 w 5 5 50 20 re f Q 5 5 50 20 re f")
    pdf = Pdf()
    for rotate in (90, 180, 270, 45, -90):
        pdf.page("BT /F1 12 Tf 72 700 Td (R) Tj ET 10 20 30 40 re f", entries=f"/Rotate {rotate}/MediaBox[10 20.5 400 600]/CropBox[20 30 300 500]")
    pdf.save("rotate")


def colors():
    pdf = Pdf()
    n3, n2, n0 = (pdf.stream("p", f"/N {n}") for n in (3, 2, 0))
    spaces = f"/ColorSpace<</Icc[/ICCBased {n3} 0 R]/Icc2[/ICCBased {n2} 0 R]/Icc0[/ICCBased {n0} 0 R]/Dn[/DeviceN[/A/B/C/D/E]/DeviceCMYK<<>>]/Sep[/Separation/X/DeviceCMYK<<>>]/Gray[/DeviceGray]/Odd[/Nope]>>"
    pdf.page("0.5 g 0.25 G 1 1 5 5 re B 1 0 0 rg .5 .6 .7 .8 K 1 1 5 5 re B BT /F1 9 Tf (x) Tj ET /Pattern cs /P1 scn 1 0 0 /P2 SCN 1 1 5 5 re B", spaces)
    pdf.page("BT /F1 9 Tf /Icc cs .1 .2 .3 scn (a) Tj /Icc2 cs .7 .8 scn (b) Tj /Icc0 cs .5 scn (c) Tj /Dn cs .1 .2 .3 .4 .5 scn (d) Tj /Sep cs .9 scn (e) Tj /Odd cs (f) Tj /Gray cs .3 sc (g) Tj ET", spaces)
    pdf.page("q /DeviceRGB cs 1 scn 1 1 2 2 re f /Pattern cs 5 scn 1 1 2 2 re f (0.5) g 1 1 2 2 re f Q 1 1 2 2 re f", spaces)
    pdf.save("colors")


def forms():
    pdf = Pdf()
    own = pdf.form("BT /G 8 Tf 3 4 Td (own) Tj ET 0 0 5 5 re f", f"/BBox[1 2 100 50]/Matrix[2 0 0 2 5 6]/Resources<</Font<</G 3 0 R>>>>")
    inherits = pdf.form("BT /F1 8 Tf (inh) Tj ET 1 0 0 1 50 50 cm", "/BBox[0 0 9 9]/Resources<<>>")
    image = pdf.stream("abcd", "/Subtype/Image/Width 2/Height(h)")
    loop = len(pdf.objects) + 1
    names = f"/XObject<</Own {own} 0 R/Inh {inherits} 0 R/Img {image} 0 R/Loop {loop} 0 R/Nest {loop + 1} 0 R/Gone 99 0 R/5 {image} 0 R>>"
    pdf.form("BT /F1 8 Tf (L) Tj ET /Loop Do /Nest Do", f"/BBox[0 0 9 9]/Resources<<{pdf.fonts}{names}>>")
    pdf.form("q /Own Do Q /Loop Do /Img Do BT /F1 7 Tf (N) Tj ET", f"/BBox[0 0 9 9]/Matrix[0 1 -1 0 0 0]/Resources<<{pdf.fonts}{names}>>")
    pdf.page("/Own Do BT /F1 9 Tf (moved) Tj ET q /Own Do Q BT (back) Tj ET", names)
    pdf.page("0 0 m 5 5 l 1 0 0 rg q 2 0 0 2 0 0 cm /Inh Do /Img Do /Gone Do /Nope Do 5 Do S Q S", names)
    pdf.page("/Nest Do /Loop Do", names)
    pdf.page([loop], names)
    pdf.save("forms")


def malformed():
    pdf = Pdf()
    for content in (
            "BT /F1 12 Tf 72 700 Td /x Tc /x Tw /x Tz /x TL /x Ts /x Tr (a) Tj /a 5 Td (b) Tj 5 /a TD (c) Tj 5 7 TD /b /c 1 2 3 4 Tm (d) Tj ET",
            "/a 1 1 1 1 1 cm /a w /a 5 m 5 /a l 1 2 3 4 5 /a c 1 2 /a 3 re 1 1 m 5 5 l S 0 /a 0 rg /a G 1 1 m 5 5 l S",
            "BT /F1 12 Tf 72 700 Td (1.5) Tc (ab) Tj ( 3 ) Tw (a b) Tj (1_0) Tc (ab) Tj (inf) Tc (1__0) Tc () Ts (1e1) Ts (e) Tj ET",
            "BT /F1 12 Tf 72 700 Td (abc) TJ (x) Tj [(x) /y true [1 2] <</a 1>> null (w)] TJ 5 Tj (n) Tj [(l)] Tj <</a (x)>> TJ true Tj (t) Tj ET",
            "Td 5 Td 1 2 3 Tm BT /F1 12 Tf 5 6 7 8 Td (a) Tj Td (b) Tj Q ET 1 2 3 4 5 6 7 cm T_a XYZ (c) Tj true true true true re f",
            "BT /F1 12 Tf 5 TJ (x) Tj ET", "BT /F1 12 Tf /x TJ ET", "1" + "0" * 200 + " 0 0 1 0 0 cm 1 w", "1" + "0" * 400 + ". Tr"):
        pdf.page(content)
    for entries in ("[0 0 10]", "[0 0 10 10 10]", "[0 0 /a 10]", "[0 0 true 10]/Matrix[true 0 0 1.5 0 0]", "[0 0 9 9]/Matrix[1 0 0 1 0]", "[0 0 9 9]/Matrix[1 0 /x 1 0 0]", "[0 0 3 0 R 9]"):
        pdf.page("BT /F1 12 Tf (x) Tj ET /X Do", f"/XObject<</X {pdf.form('1 1 2 2 re f', '/BBox' + entries)} 0 R>>")
    pdf.page("", f"/ColorSpace<</A[/ICCBased {pdf.stream('p')} 0 R]>>")
    pdf.page("", "/ColorSpace<</A[]>>")
    pdf.save("malformed")


def marked():
    pages("marked",
          "BT /F1 12 Tf /P <</MCID 0>> BDC (a) Tj /Span <</MCID 1>> BDC (b) Tj EMC (c) Tj EMC /Artifact BMC (d) Tj EMC /P /MC0 BDC (e) Tj EMC /P <</MCID 2.5>> BDC (f) Tj ET",
          "/Figure <</MCID 3>> BDC 1 1 5 5 re 2 2 m 3 3 l S EMC 1 1 m 2 2 l S /L <</MCID 4>> BDC S EMC BT /F1 9 Tf (x) Tj ET /M <</MCID 5>> BDC f",
          "(tag) BMC BT /F1 9 Tf (x) Tj ET /DP1 <</MCID 9>> DP BT (y) Tj ET /T#c3#a4#18 <</MCID 1>> BDC BT (z) Tj ET",
          "/P <</MCID 3>> BDC BI /W 2 /H 2 ID abcd\nEI EMC BI /Width 2 /Height 2 ID abcd\nEI BI /W 1 /H (x) /F /A85 ID 87cURD~> EI BT /F1 9 Tf (after) Tj ET")


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    for write in (text, paths, colors, forms, malformed, marked):
        write()

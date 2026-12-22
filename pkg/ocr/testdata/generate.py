"""Write the OCR fixtures this package makes itself, and what the original prints for every
fixture in ocr/ with a fake vision model.

The fake answers "OCR <mime type> <byte count> <crc32>" and a line that needs escaping. For PDFs
the original renders most pictures with PDFium, which the port cannot match byte for byte, so
there the fake leaves out the byte count and checksum of PNG pictures (mode "pdf").

Run with the original's virtualenv from the repository root:
    python pkg/ocr/testdata/generate.py /path/to/markitdown/packages/markitdown-ocr
"""
import base64, io, os, sys, warnings, zlib
from types import SimpleNamespace

ocr_pkg = sys.argv[1]
here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ocr")
sys.path.insert(0, os.path.join(ocr_pkg, "src"))
from PIL import Image, ImageDraw  # noqa: E402
from markitdown import MarkItDown  # noqa: E402
from markitdown_ocr._plugin import register_converters  # noqa: E402


def picture(mode, size):
    im = Image.new("RGB", size, "white")
    d = ImageDraw.Draw(im)
    d.rectangle((5, 5, size[0] // 2, size[1] // 2), fill=(200, 30, 30))
    d.text((10, size[1] - 20), "Hello OCR", fill=(0, 0, 0))
    return im.convert(mode)


def jpeg(mode, size):
    b = io.BytesIO()
    picture(mode, size).save(b, format="JPEG")
    return b.getvalue()


def one_image_pdf(image_dict, data, text=b"A small picture with a big stream"):
    content = b"BT /F1 12 Tf 72 700 Td (" + text + b") Tj ET\nq 100 0 0 100 72 500 cm /I Do Q\n"
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> /XObject << /I 5 0 R >> >> /Contents 6 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        image_dict + b" /Length %d >>stream\n" % len(data) + data + b"\nendstream",
        b"<< /Length %d >>stream\n" % len(content) + content + b"\nendstream",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, body in enumerate(objs, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % i + body + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    for o in offsets:
        out += b"%010d 00000 n \n" % o
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)
    return bytes(out)


def mixed_pdf():
    """Text around pictures: a JPEG sent as it is, one reaching past the page's edge, one with a
    soft mask, one with a Decode array, and a Flate gray picture inside a form, on a 90-degree
    page and an upright one."""
    rgb, gray = jpeg("RGB", (120, 60)), jpeg("L", (90, 40))
    mask = zlib.compress(bytes([128]) * (120 * 60))
    flate = zlib.compress(picture("L", (64, 32)).tobytes())
    objs = []

    def add(body):
        objs.append(body)
        return len(objs)

    def stream(d, data):
        return d.encode() + b" /Length %d >>stream\n" % len(data) + data + b"\nendstream"

    font = add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    im_rgb = add(stream("<< /Type /XObject /Subtype /Image /Width 120 /Height 60 /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode", rgb))
    im_gray = add(stream("<< /Type /XObject /Subtype /Image /Width 90 /Height 40 /ColorSpace /DeviceGray /BitsPerComponent 8 /Filter /DCTDecode", gray))
    smask = add(stream("<< /Type /XObject /Subtype /Image /Width 120 /Height 60 /ColorSpace /DeviceGray /BitsPerComponent 8 /Filter /FlateDecode", mask))
    im_masked = add(stream(f"<< /Type /XObject /Subtype /Image /Width 120 /Height 60 /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /SMask {smask} 0 R", rgb))
    im_decode = add(stream("<< /Type /XObject /Subtype /Image /Width 90 /Height 40 /ColorSpace /DeviceGray /BitsPerComponent 8 /Filter /DCTDecode /Decode [1 0]", gray))
    im_flate = add(stream("<< /Type /XObject /Subtype /Image /Width 64 /Height 32 /ColorSpace /DeviceGray /BitsPerComponent 8 /Filter /FlateDecode", flate))
    form = add(stream(f"<< /Type /XObject /Subtype /Form /BBox [0 0 200 100] /Resources << /XObject << /F {im_flate} 0 R >> >>", b"q 128 0 0 64 10 10 cm /F Do Q"))
    xobjects = f"/XObject << /A {im_rgb} 0 R /B {im_gray} 0 R /C {im_masked} 0 R /D {im_decode} 0 R /G {form} 0 R >>"
    res = f"<< /Font << /F1 {font} 0 R >> {xobjects} >>"
    c1 = (b"BT /F1 14 Tf 72 740 Td (Text before the pictures) Tj ET\n"
          b"q 240 0 0 120 72 600 cm /A Do Q\n"
          b"BT /F1 12 Tf 72 560 Td (Between pictures) Tj ET\n"
          b"q 180 0 0 80 500 480 cm /B Do Q\n"
          b"q 120 0 0 60 72 380 cm /C Do Q\n"
          b"BT /F1 12 Tf 72 360 Td (After the masked one) Tj 0 -14 Td (and a second line) Tj ET\n"
          b"q 90 0 0 40 72 280 cm /D Do Q\n"
          b"q 1 0 0 1 300 150 cm /G Do Q\n"
          b"BT /F1 10 Tf 72 100 Td (The end) Tj ET\n")
    c2 = b"BT /F1 12 Tf 72 500 Td (Turned page) Tj ET\nq 240 0 0 120 72 300 cm /A Do Q\n"
    s1 = add(stream("<<", c1))
    s2 = add(stream("<<", c2))
    pages_num = len(objs) + 4
    p1 = add(f"<< /Type /Page /Parent {pages_num} 0 R /MediaBox [0 0 612 792] /Resources {res} /Contents {s1} 0 R >>".encode())
    p2 = add(f"<< /Type /Page /Parent {pages_num} 0 R /MediaBox [0 0 612 792] /Rotate 90 /Resources {res} /Contents {s2} 0 R >>".encode())
    cat = add(f"<< /Type /Catalog /Pages {pages_num} 0 R >>".encode())
    assert add(f"<< /Type /Pages /Kids [{p1} 0 R {p2} 0 R] /Count 2 >>".encode()) == pages_num
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, body in enumerate(objs, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % i + body + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    for o in offsets:
        out += b"%010d 00000 n \n" % o
    out += b"trailer\n<< /Size %d /Root %d 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, cat, xref)
    return bytes(out)


def made_fixtures():
    for mode, name in (("RGB", "rgb"), ("L", "gray"), ("1", "bw"), ("P", "pal"), ("CMYK", "cmyk")):
        picture(mode, (160, 90)).save(os.path.join(here, f"gen_{name}.pdf"))
    a, b = picture("RGB", (100, 60)), picture("L", (80, 50))
    a.save(os.path.join(here, "gen_two_pages.pdf"), save_all=True, append_images=[b])
    with open(os.path.join(here, "gen_mixed.pdf"), "wb") as f:
        f.write(mixed_pdf())
    # A 10 by 10 picture whose stream inflates to 64 MB: only its first 100 bytes may be read.
    bomb = zlib.compress(bytes(64 * 1024 * 1024), 9)
    with open(os.path.join(here, "gen_big_stream.pdf"), "wb") as f:
        f.write(one_image_pdf(b"<< /Type /XObject /Subtype /Image /Width 10 /Height 10 /ColorSpace /DeviceGray /BitsPerComponent 8 /Filter /FlateDecode", bomb))
    # Damaged and odd input.
    for name, data in (("edge_empty.pdf", b""), ("edge_garbage.pdf", b"%PDF-1.4\nnot really a pdf\n")):
        with open(os.path.join(here, name), "wb") as f:
            f.write(data)
    zero = b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n2 0 obj<</Type/Pages/Kids[]/Count 0>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF\n"
    with open(os.path.join(here, "edge_no_pages.pdf"), "wb") as f:
        f.write(zero)
    # Without a model: the converters run with no OCR service.
    import shutil
    for name in ("docx_image_start.docx", "pptx_image_start.pptx", "xlsx_image_start.xlsx", "pdf_image_start.pdf"):
        shutil.copy(os.path.join(here, name), os.path.join(here, "nollm_" + name))


mode = "bytes"


def answer(prompt, uri):
    if prompt.startswith("Write a detailed caption"):
        return ""
    head, b64 = uri.split(",", 1)
    data = base64.b64decode(b64)
    mime = head[5:-7]
    if mode == "pdf" and mime == "image/png":
        return f"OCR {mime}\nline2 <&> é"
    return f"OCR {mime} {len(data)} {zlib.crc32(data):08x}\nline2 <&> é"


class Completions:
    def create(self, model, messages):
        c = messages[0]["content"]
        text = answer(c[0]["text"], c[1]["image_url"]["url"])
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=text))])


def convert(path, llm):
    kw = {"llm_client": SimpleNamespace(chat=SimpleNamespace(completions=Completions())), "llm_model": "m"} if llm else {}
    md = MarkItDown(**kw)
    register_converters(md, **kw)
    try:
        return md.convert(path).markdown
    except Exception as e:
        return f"ERROR {type(e).__name__}"


made_fixtures()
warnings.simplefilter("ignore")
for name in sorted(os.listdir(here)):
    if name.endswith(".md"):
        continue
    path = os.path.join(here, name)
    mode = "pdf" if name.endswith(".pdf") else "bytes"
    with open(path + ".md", "w") as f:
        f.write(convert(path, not name.startswith("nollm_")))
    print(name)


# What `picture_bytes` should answer for the first picture of each PDF: its MIME type and the
# CRC-32 of the JPEG bytes, or of the RGB pixels of a PNG.
import pdfplumber  # noqa: E402

rows = []
for name in sorted(os.listdir(here)):
    if not name.endswith(".pdf") or name.startswith(("edge_", "nollm_")):
        continue
    with pdfplumber.open(os.path.join(here, name)) as pdf:
        s = pdf.pages[0].images[0]["stream"]
        filters = [f.name for f, _ in s.get_filters()]
        if filters and filters[-1] == "DCTDecode":
            rows.append(f"{name}\timage/jpeg\t{zlib.crc32(s.get_data()):08x}")
            continue
        w, h = s["Width"], s["Height"]
        if name == "gen_big_stream.pdf":
            rgb = bytes(10 * 10 * 3)
        elif name.startswith("gen_"):
            kind = name[4:-4]
            mode = {"bw": "1", "pal": "P", "rgb": "RGB", "gray": "L", "cmyk": "CMYK"}.get(kind)
            rgb = picture(mode, (160, 90)).convert("RGB").tobytes()
        else:
            rgb = Image.frombytes("RGB", (w, h), s.get_data()).tobytes()
        rows.append(f"{name}\timage/png\t{zlib.crc32(rgb):08x}")
with open(os.path.join(here, "..", "pictures.tsv"), "w") as f:
    f.write("\n".join(rows) + "\n")

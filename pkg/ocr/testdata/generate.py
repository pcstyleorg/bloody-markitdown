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


def made_fixtures():
    for mode, name in (("RGB", "rgb"), ("L", "gray"), ("1", "bw"), ("P", "pal"), ("CMYK", "cmyk")):
        picture(mode, (160, 90)).save(os.path.join(here, f"gen_{name}.pdf"))
    a, b = picture("RGB", (100, 60)), picture("L", (80, 50))
    a.save(os.path.join(here, "gen_two_pages.pdf"), save_all=True, append_images=[b])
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
        if name.startswith("gen_"):
            kind = name[4:-4]
            mode = {"bw": "1", "pal": "P", "rgb": "RGB", "gray": "L", "cmyk": "CMYK"}.get(kind)
            rgb = picture(mode, (160, 90)).convert("RGB").tobytes()
        else:
            rgb = Image.frombytes("RGB", (w, h), s.get_data()).tobytes()
        rows.append(f"{name}\timage/png\t{zlib.crc32(rgb):08x}")
with open(os.path.join(here, "..", "pictures.tsv"), "w") as f:
    f.write("\n".join(rows) + "\n")

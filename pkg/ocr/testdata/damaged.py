"""What the original's validate_image says about each probe image cut short or with one byte
changed. TIFF, ICO and WebP are left out: Pillow reads far more of them than the port does.

    python pkg/ocr/testdata/damaged.py pkg/ocr/testdata/images pkg/ocr/testdata/damaged.tsv
"""
import os, sys, warnings
sys.path.insert(0, os.environ.get("MARKITDOWN_OCR_SRC", "../markitdown/packages/markitdown-ocr/src"))
from markitdown import ResourceLimitExceeded
from markitdown_ocr._limits import OCRLimits, validate_image
warnings.simplefilter("ignore")
d = sys.argv[1]
out = []
for name in sorted(os.listdir(d)):
    if name.endswith((".tif", ".ico", ".webp")):
        continue
    data = open(os.path.join(d, name), "rb").read()
    variants = [("cut", k, data[:k]) for k in range(min(len(data), 101))]
    for k in range(min(len(data), 64)):
        for f in (0x00, 0xFF, 0x80):
            b = bytearray(data); b[k] = f; variants.append((f"flip{f}", k, bytes(b)))
    for kind, k, v in variants:
        try:
            r = validate_image(v, OCRLimits())
        except ResourceLimitExceeded as e:
            r = f"Limit: {e}"
        except Exception as e:
            r = f"{type(e).__name__}: {e}"
        out.append(f"{name}\t{kind}\t{k}\t{r}")
open(sys.argv[2], "w").write("\n".join(out) + "\n")

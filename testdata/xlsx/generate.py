"""Writes expected.txt: what the original makes of every workbook in this folder.

  python generate.py

Each block starts with `== NAME MODE`. In the mode `images`, `_image_to_html` answers a line
about the picture it was given. A failure is written as `!Exception: message`; the wording of XML
errors is left out, because the parsers differ.
"""
import io, pathlib, warnings, zlib

from markitdown import StreamInfo
from markitdown.converters import XlsxConverter

warnings.filterwarnings("ignore")
HERE = pathlib.Path(__file__).parent


class Described(XlsxConverter):
    def _image_to_html(self, image_stream, stream_info, **kwargs):
        data = image_stream.read()
        if not data:
            return None
        return f"<p><b>{stream_info.filename}</b> {stream_info.extension} {stream_info.mimetype} {len(data)} {zlib.crc32(data)}</p>"


def run(converter, data):
    try:
        return converter.convert(io.BytesIO(data), StreamInfo(extension=".xlsx")).markdown
    except Exception as e:
        name = type(e).__name__
        return f"!{name}" if name in ("ParseError", "XMLSyntaxError", "EntitiesForbidden") else f"!{name}: {e}"


out = ""
for path in sorted(HERE.glob("*.xlsx")):
    for mode, converter in (("tables", XlsxConverter()), ("images", Described())):
        out += f"== {path.stem} {mode}\n{run(converter, path.read_bytes())}\n"
(HERE / "expected.txt").write_bytes(out.encode())

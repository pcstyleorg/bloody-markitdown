"""Writes the expected output for the .xls files here from the original XlsConverter.

The inputs are built by hand (BIFF records written with `struct`, or workbooks written with
xlwt) to reach record types and BIFF versions the fixtures do not. Run it with the original's
Python:

    python testdata/xls/generate.py

Each `<name>.xls` gets `<name>.xls.md`: the Markdown, or `ERR <exception type>: <message>`.
"""

import io
import pathlib
import warnings

from markitdown._stream_info import StreamInfo
from markitdown.converters import XlsConverter

warnings.filterwarnings("ignore")
here = pathlib.Path(__file__).parent
for path in sorted(here.glob("*.xls")):
    try:
        text = XlsConverter().convert(io.BytesIO(path.read_bytes()), StreamInfo(extension=".xls")).markdown
    except Exception as exc:
        text = f"ERR {type(exc).__name__}: {exc}"
    (here / f"{path.name}.md").write_text(text, "utf-8", newline="")

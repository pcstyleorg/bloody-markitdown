"""Writes testdata/expected from the original MarkItDown.

Run it with a Python that has `markitdown[all]` installed:

    python testdata/generate.py

Each file is converted the way the command line would convert it. A failure is recorded as the
exception's type and text in a `.error` file.
"""

import pathlib
import warnings

from markitdown import MarkItDown

warnings.filterwarnings("ignore")
here = pathlib.Path(__file__).parent
out = here / "expected"
out.mkdir(exist_ok=True)
for old in out.iterdir():
    old.unlink()

md = MarkItDown()
for path in sorted((here / "files").iterdir()):
    for suffix, options in (("", {}), (".keep-data-uris", {"keep_data_uris": True})):
        if suffix and path.suffix not in (".docx", ".pptx", ".html"):
            continue
        name = f"{path.name}{suffix}"
        try:
            result = md.convert_local(str(path), **options)
        except Exception as exc:
            text = str(exc).replace(str(here / "files") + "/", "")
            (out / f"{name}.error").write_text(f"{type(exc).__name__}\n{text}\n", "utf-8", newline="")
        else:
            text = result.markdown.replace(str(here / "files") + "/", "")
            (out / f"{name}.md").write_text(text, "utf-8", newline="")

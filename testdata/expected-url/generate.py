"""Writes testdata/expected-url: the Wikipedia and Bing converters run on pages fetched from a URL.

    python testdata/expected-url/generate.py

`<name>.md` is what `MarkItDown.convert_local` prints given the URL. `<name>.raw.md` is what the
converter itself returns, before MarkItDown trims lines, and `<name>.title` its title.
"""

import io
import pathlib
import warnings

from markitdown import MarkItDown, StreamInfo
from markitdown.converters import BingSerpConverter, WikipediaConverter

warnings.filterwarnings("ignore")
here = pathlib.Path(__file__).parent
files = here.parent / "files"
cases = [
    ("test_wikipedia.html", "https://en.wikipedia.org/wiki/Microsoft", WikipediaConverter()),
    ("test_serp.html", "https://www.bing.com/search?q=microsoft+wikipedia", BingSerpConverter()),
]
for name, url, converter in cases:
    data = (files / name).read_bytes()
    info = StreamInfo(url=url, extension=".html")
    assert converter.accepts(io.BytesIO(data), info)
    raw = converter.convert(io.BytesIO(data), info)
    (here / f"{name}.raw.md").write_text(raw.markdown, "utf-8", newline="")
    (here / f"{name}.title").write_text(raw.title or "", "utf-8", newline="")
    full = MarkItDown().convert_local(str(files / name), url=url)
    (here / f"{name}.md").write_text(full.markdown, "utf-8", newline="")

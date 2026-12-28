"""Time the two commands and a reused Python converter on the same offline inputs."""

import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from time import perf_counter

binary = Path(sys.argv[1]).resolve()
files = sorted(p for p in Path('testdata/files').iterdir() if p.suffix not in {'.bin', '.mp3', '.m4a', '.wav'})


def command(executable, path):
    start = perf_counter()
    output = subprocess.check_output([executable, path], stdin=subprocess.DEVNULL, timeout=90)
    return perf_counter() - start, output


rows = []
for path in files:
    python, expected = command('markitdown', path)
    runs = [command(binary, path) for _ in range(5)]
    rows.append(dict(file=path.name, python=python, blood=median(t for t, _ in runs),
                     same=all(out == expected for _, out in runs)))

# Import after the subprocess measurements so the parent stays small during fork.
from markitdown import MarkItDown

converter = MarkItDown()
for path in files:
    converter.convert(path.as_posix())
for path, row in zip(files, rows):
    times = []
    for _ in range(3):
        start = perf_counter()
        converter.convert(path.as_posix())
        times.append(perf_counter() - start)
    row['loaded'] = median(times)
    print(json.dumps(row))
print('Files:', len(rows), 'Identical CLI outputs:', sum(r['same'] for r in rows))
for key in ('python', 'loaded', 'blood'):
    print(key, 'seconds:', sum(r[key] for r in rows))

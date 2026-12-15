"""Execute selected research notebooks using the project kernel."""

import os
import sys
from pathlib import Path

import nbformat
from nbclient import NotebookClient

os.environ["PATH"] = str(Path(sys.executable).parent) + os.pathsep + os.environ["PATH"]
for path in sorted(Path("notebooks").glob("[01][0-9]_*.ipynb")):
    if path.name[:2] < "02" or (len(sys.argv) == 1 and path.name[:2] > "05"):
        continue
    if len(sys.argv) > 1 and path.name[:2] not in sys.argv[1:]:
        continue
    nb = nbformat.read(path, as_version=4)
    NotebookClient(nb, timeout=900, kernel_name="python3").execute()
    nbformat.write(nb, path)
    print("Executed", path, flush=True)

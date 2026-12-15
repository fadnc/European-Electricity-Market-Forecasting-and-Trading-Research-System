"""Execute and persist outputs with the active interpreter's kernel."""
from pathlib import Path
import nbformat
from nbclient import NotebookClient

path = Path("notebooks/01_data_audit.ipynb")
nb = nbformat.read(path, as_version=4)
NotebookClient(nb, timeout=900, kernel_name="python3").execute()
nbformat.write(nb,path)
print("Executed",path)


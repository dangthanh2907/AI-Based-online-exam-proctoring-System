from pathlib import Path
ROOT=Path(__file__).resolve().parent/"weights"
def weight_path(name):
    path=ROOT/name
    if not path.exists(): raise FileNotFoundError(path)
    return str(path)

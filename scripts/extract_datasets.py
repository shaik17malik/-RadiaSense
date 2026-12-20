"""Extracts any .zip found in datasets/raw/* into the same folder (originals are kept)."""
import zipfile
from _common import RAW

found = False
for z in RAW.rglob("*.zip"):
    found = True
    out = z.parent
    if any(p for p in out.iterdir() if p.is_dir()):
        print(f"skip (already extracted?): {z.name}"); continue
    print(f"extracting {z} ...")
    with zipfile.ZipFile(z) as zf:
        for m in zf.namelist():                       # zip-slip protection
            if not (out / m).resolve().is_relative_to(out.resolve()):
                raise SystemExit(f"Unsafe path in zip: {m}")
        zf.extractall(out)
if not found:
    print("No .zip files in datasets/raw. Nothing to extract.")

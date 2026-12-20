"""Checks every image (corrupt/size), detects exact duplicates by hash, writes datasets/metadata/<id>_summary.json."""
import hashlib, json
from collections import Counter
from PIL import Image
from _common import RAW, META, IMG_EXT

SETS = {"brain_mri": "brain_tumor_mri", "nih_cxr14": "nih_chestxray14", "covid_qu": "covid19_radiography", "openi": "openi"}
META.mkdir(parents=True, exist_ok=True)
for sid, folder in SETS.items():
    root = RAW / folder
    files = [p for p in root.rglob("*") if p.suffix.lower() in IMG_EXT] if root.exists() else []
    if not files:
        print(f"[{sid}] not downloaded — skipped"); continue
    bad, hashes, dups, sizes, classes = [], {}, [], Counter(), Counter()
    for p in files:
        try:
            with Image.open(p) as im:
                im.verify()
            with Image.open(p) as im:
                sizes[f"{im.width}x{im.height}"] += 1
        except Exception:
            bad.append(str(p.relative_to(RAW))); continue
        h = hashlib.md5(p.read_bytes()).hexdigest()
        (dups.append(str(p.relative_to(RAW))) if h in hashes else hashes.__setitem__(h, p))
        classes[p.parent.name] += 1
    summ = {"images": len(files), "corrupted": len(bad), "corrupted_files": bad[:50], "duplicates": len(dups), "duplicate_files": dups[:50],
            "top_dimensions": sizes.most_common(5), "folder_counts": dict(classes.most_common(30))}
    (META / f"{sid}_summary.json").write_text(json.dumps(summ, indent=2))
    print(f"[{sid}] {len(files)} images, {len(bad)} corrupted, {len(dups)} duplicates")

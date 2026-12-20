"""Builds reproducible split CSVs in datasets/processed/ (originals untouched).
 brain : folder-per-class dataset. The Kaggle set ships Training/ and Testing/; we split Training into train/val and keep Testing as test.
         Exact-duplicate images (md5) are removed from train/val if they appear in test (leakage guard).
 chest : NIH ChestX-ray14, patient-level split using 'Patient ID' from Data_Entry_2017.csv (no patient appears in two splits)."""
import argparse, hashlib, random
import pandas as pd
from _common import RAW, PROC, IMG_EXT

ap = argparse.ArgumentParser()
ap.add_argument("--task", choices=["brain", "chest"], required=True)
ap.add_argument("--subset", type=int, default=0, help="limit to N images/rows (quick mode); 0 = all")
ap.add_argument("--seed", type=int, default=42)
a = ap.parse_args()
PROC.mkdir(parents=True, exist_ok=True)
random.seed(a.seed)

if a.task == "brain":
    root = RAW / "brain_tumor_mri"
    if not root.exists(): raise SystemExit("Brain MRI dataset not found in datasets/raw/brain_tumor_mri (see docs/DATASET_GUIDE.md)")
    rows = []
    for split in ("Training", "Testing"):
        for p in (root / split).rglob("*"):
            if p.suffix.lower() in IMG_EXT:
                rows.append({"path": str(p), "label": p.parent.name, "orig": split, "md5": hashlib.md5(p.read_bytes()).hexdigest()})
    df = pd.DataFrame(rows)
    if df.empty: raise SystemExit("No images found. Expected datasets/raw/brain_tumor_mri/Training/<class>/*.jpg")
    test_hashes = set(df[df.orig == "Testing"].md5)
    df = df[~((df.orig == "Training") & df.md5.isin(test_hashes))].drop_duplicates(subset=["md5", "orig"])
    if a.subset: df = df.groupby("label", group_keys=False).apply(lambda g: g.sample(min(len(g), a.subset // 4), random_state=a.seed))
    tr = df[df.orig == "Training"].sample(frac=1, random_state=a.seed)
    nval = int(len(tr) * 0.15)
    out = pd.concat([tr.iloc[nval:].assign(split="train"), tr.iloc[:nval].assign(split="val"), df[df.orig == "Testing"].assign(split="test")])
    out[["path", "label", "split"]].to_csv(PROC / "brain_splits.csv", index=False)
    print(out.groupby(["split", "label"]).size().unstack(fill_value=0))
else:
    root = RAW / "nih_chestxray14"
    csv = next(root.rglob("Data_Entry_2017*.csv"), None) if root.exists() else None
    if csv is None: raise SystemExit("Data_Entry_2017.csv not found in datasets/raw/nih_chestxray14 (see docs/DATASET_GUIDE.md)")
    imgs = {p.name: p for p in root.rglob("*.png")}
    df = pd.read_csv(csv)
    df = df[df["Image Index"].isin(imgs)].copy()
    if df.empty: raise SystemExit("CSV found but no matching PNG images extracted.")
    df["path"] = df["Image Index"].map(lambda n: str(imgs[n]))
    if a.subset:
        keep = df["Patient ID"].drop_duplicates().sample(frac=1, random_state=a.seed)
        df = df[df["Patient ID"].isin(keep.iloc[: max(1, a.subset // 3)])]
    pids = list(df["Patient ID"].unique()); random.shuffle(pids)
    n = len(pids); sp = {p: "train" for p in pids[: int(.7 * n)]}
    sp.update({p: "val" for p in pids[int(.7 * n): int(.85 * n)]}); sp.update({p: "test" for p in pids[int(.85 * n):]})
    df["split"] = df["Patient ID"].map(sp)
    from backend.services.model_manager import CHEST_LABELS
    for l in CHEST_LABELS:
        df[l] = df["Finding Labels"].str.contains(l.replace("_", " ") if l == "Pleural_Thickening" else l, regex=False).astype(int)
    df[["path", "Patient ID", "split"] + CHEST_LABELS].to_csv(PROC / "chest_splits.csv", index=False)
    print(df.split.value_counts()); print("No Finding rows:", int((df["Finding Labels"] == "No Finding").sum()))

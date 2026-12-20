"""EDA on whatever datasets are really present. Saves PNG charts in outputs/eda/ and a text summary."""
import json
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, pandas as pd
from _common import PROC, META, ROOT
out = ROOT / "outputs" / "eda"; out.mkdir(parents=True, exist_ok=True); lines = []
for name in ("brain", "chest"):
    f = PROC / f"{name}_splits.csv"
    if not f.exists(): lines.append(f"{name}: splits not found (run prepare_datasets.py)"); continue
    df = pd.read_csv(f)
    if name == "brain":
        t = df.groupby(["split", "label"]).size().unstack(fill_value=0); t.plot.bar(figsize=(7, 4), title="Brain MRI class distribution per split")
    else:
        from backend.services.model_manager import CHEST_LABELS
        t = df[CHEST_LABELS].sum().sort_values(); t.plot.barh(figsize=(7, 5), title="NIH ChestX-ray14 label counts (multi-label)")
    plt.tight_layout(); plt.savefig(out / f"{name}_distribution.png", dpi=120); plt.close()
    lines.append(f"{name}: {len(df)} images; splits {df.split.value_counts().to_dict()}")
for f in META.glob("*_summary.json"):
    s = json.loads(f.read_text()); lines.append(f"{f.stem}: {s['images']} images, {s['corrupted']} corrupted, {s['duplicates']} duplicates")
(out / "dataset_summary.txt").write_text("\n".join(lines)); print("\n".join(lines))

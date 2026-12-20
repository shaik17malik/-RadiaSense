"""Transfer-learning trainer (ResNet50 / VGG16 / ViT-B/16) for chest (multi-label) or brain (multi-class).
Saves a checkpoint ONLY from real training: trained_models/<task_dir>/<arch>.pt  (+ .metrics.json after evaluate_models.py).
ImageNet weights are used as initialisation (downloaded by torchvision, needs internet once)."""
import argparse, time, json, random
import numpy as np, pandas as pd, torch, torch.nn as nn
from PIL import Image
from torch.utils.data import Dataset, DataLoader
import torchvision.transforms as T, torchvision.models as tvm
from _common import PROC, ROOT
from backend.services.model_manager import CHEST_LABELS, build_arch
from backend.services.preprocessing import MEAN, STD, IMG_SIZE, MODEL_PREPROCESSING

ap = argparse.ArgumentParser()
ap.add_argument("--task", choices=["chest", "brain"], required=True)
ap.add_argument("--arch", choices=["resnet50", "vgg16", "vit_b_16"], required=True)
ap.add_argument("--epochs", type=int, default=5); ap.add_argument("--batch-size", type=int, default=16)
ap.add_argument("--lr", type=float, default=1e-4); ap.add_argument("--patience", type=int, default=3)
ap.add_argument("--quick", action="store_true", help="tiny run on <=600 training images to verify the pipeline (accuracy will be poor)")
ap.add_argument("--freeze-early", action="store_true", help="freeze early backbone layers and train the upper layers + head from cached features (fast on CPU)")
ap.add_argument("--max-train", type=int, default=0, help="balanced cap on training images (0 = use all)")
ap.add_argument("--resume", action="store_true"); ap.add_argument("--seed", type=int, default=42)
ap.add_argument("--workers", type=int, default=0)
a = ap.parse_args()
random.seed(a.seed); np.random.seed(a.seed); torch.manual_seed(a.seed)
dev = torch.device("cuda" if torch.cuda.is_available() else "cpu"); print("device:", dev)

csv = PROC / ("chest_splits.csv" if a.task == "chest" else "brain_splits.csv")
if not csv.exists(): raise SystemExit(f"{csv.name} missing. Run: python scripts/prepare_datasets.py --task {a.task}")
df = pd.read_csv(csv)
if a.task == "chest": labels, task = CHEST_LABELS, "multilabel"
else: labels, task = sorted(df.label.unique()), "multiclass"
if a.quick:
    df = pd.concat([df[df.split == "train"].head(600), df[df.split == "val"].head(200), df[df.split == "test"].head(200)])
elif a.max_train and task == "multiclass":
    tr_df = df[df.split == "train"]
    per_cls = max(1, a.max_train // len(labels))
    tr_bal = pd.concat([tr_df[tr_df.label == l].sample(min(len(tr_df[tr_df.label == l]), per_cls), random_state=a.seed) for l in labels])
    df = pd.concat([tr_bal.sample(frac=1, random_state=a.seed), df[df.split != "train"]], ignore_index=True)

norm = T.Normalize(MEAN, STD)
tf_train = T.Compose([T.Grayscale(3), T.Resize((IMG_SIZE, IMG_SIZE)), T.RandomRotation(8), T.RandomHorizontalFlip(0.5 if a.task == "brain" else 0.0),
                      T.ColorJitter(.15, .15), T.ToTensor(), norm])
tf_eval = T.Compose([T.Grayscale(3), T.Resize((IMG_SIZE, IMG_SIZE)), T.ToTensor(), norm])   # same math as backend preprocessing


class DS(Dataset):
    def __init__(s, d, tf): s.d, s.tf = d.reset_index(drop=True), tf
    def __len__(s): return len(s.d)
    def __getitem__(s, i):
        r = s.d.iloc[i]; x = s.tf(Image.open(r["path"]))
        y = torch.tensor(r[labels].values.astype("float32")) if task == "multilabel" else torch.tensor(labels.index(r["label"]))
        return x, y


mk = lambda sp, tf, sh: DataLoader(DS(df[df.split == sp], tf), batch_size=a.batch_size, shuffle=sh, num_workers=a.workers)
tr, va = mk("train", tf_train, True), mk("val", tf_eval, False)

if a.arch == "resnet50": m = tvm.resnet50(weights=tvm.ResNet50_Weights.IMAGENET1K_V2); m.fc = nn.Linear(m.fc.in_features, len(labels))
elif a.arch == "vgg16": m = tvm.vgg16(weights=tvm.VGG16_Weights.IMAGENET1K_V1); m.classifier[6] = nn.Linear(4096, len(labels))
else: m = tvm.vit_b_16(weights=tvm.ViT_B_16_Weights.IMAGENET1K_V1); m.heads.head = nn.Linear(m.heads.head.in_features, len(labels))
m.to(dev)
FREEZE_SPEC = {
    "resnet50": {
        "prefixes": ("layer4.", "fc."),
        "modules": lambda mod: (mod.layer4, mod.fc),
        "stem": lambda mod, x: mod.layer3(mod.layer2(mod.layer1(mod.maxpool(mod.relu(mod.bn1(mod.conv1(x))))))),
        "head": lambda mod, x: mod.fc(torch.flatten(mod.avgpool(mod.layer4(x)), 1)),
    },
    "vgg16": {
        "prefixes": ("features.24.", "features.25.", "features.26.", "features.27.", "features.28.", "features.29.", "features.30.", "classifier."),
        "modules": lambda mod: (mod.features[24:], mod.classifier),
        "stem": lambda mod, x: mod.features[:24](x),
        "head": lambda mod, x: mod.classifier(torch.flatten(mod.avgpool(mod.features[24:](x)), 1)),
    },
    "vit_b_16": {
        "prefixes": ("encoder.layers.encoder_layer_10.", "encoder.layers.encoder_layer_11.", "encoder.ln.", "heads."),
        "modules": lambda mod: (mod.encoder.layers[10:], mod.encoder.ln, mod.heads),
        "stem": lambda mod, x: mod.encoder.layers[:10](
            mod.encoder.dropout(torch.cat([mod.class_token.expand(len(x), -1, -1), mod._process_input(x)], dim=1) + mod.encoder.pos_embedding)
        ),
        "head": lambda mod, x: mod.heads(mod.encoder.ln(mod.encoder.layers[10:](x))[:, 0]),
    },
}

freeze_early = a.freeze_early and a.arch in FREEZE_SPEC
if freeze_early:
    prefixes = FREEZE_SPEC[a.arch]["prefixes"]
    for n, p in m.named_parameters():
        if not n.startswith(prefixes):
            p.requires_grad_(False)
if task == "multilabel":
    pos = df[df.split == "train"][labels].sum().values; neg = (df.split == "train").sum() - pos
    crit = nn.BCEWithLogitsLoss(pos_weight=torch.tensor(np.clip(neg / np.maximum(pos, 1), 1, 50), dtype=torch.float32, device=dev))  # class imbalance
else:
    cnt = df[df.split == "train"].label.value_counts(); w = torch.tensor([len(df) / cnt[l] for l in labels], dtype=torch.float32, device=dev)
    crit = nn.CrossEntropyLoss(weight=w / w.mean())
opt = torch.optim.AdamW([p for p in m.parameters() if p.requires_grad], lr=a.lr, weight_decay=1e-4)
out = ROOT / "trained_models" / ("chest_xray" if a.task == "chest" else "brain_mri") / ({"resnet50": "resnet50", "vgg16": "vgg16", "vit_b_16": "vit"}[a.arch] + ".pt")
hist, best, bad, start = [], 1e9, 0, 0
if a.resume and out.with_suffix(".last.pt").exists():
    c = torch.load(out.with_suffix(".last.pt"), map_location=dev, weights_only=False)
    m.load_state_dict(c["state_dict"]); opt.load_state_dict(c["opt"]); hist, best, start = c["history"], c["best"], c["epoch"]; print("resumed at epoch", start)


def _extract_features(loader):
    """Cache frozen backbone features once so CPU epochs only run the trainable upper layers."""
    m.eval(); F, Y = [], []
    stem_fn = FREEZE_SPEC[a.arch]["stem"]
    with torch.no_grad():
        for x, y in loader:
            F.append(stem_fn(m, x.to(dev)).cpu()); Y.append(y)
    return torch.utils.data.TensorDataset(torch.cat(F), torch.cat(Y))


if freeze_early:
    t_feat = time.time()
    tr = DataLoader(_extract_features(mk("train", tf_eval, False)), batch_size=a.batch_size, shuffle=True)
    va = DataLoader(_extract_features(mk("val", tf_eval, False)), batch_size=a.batch_size, shuffle=False)
    print(f"cached {a.arch} early features in {time.time() - t_feat:.1f}s")


def run(loader, train):
    if freeze_early:
        m.eval()
        for sub in FREEZE_SPEC[a.arch]["modules"](m):
            sub.train(train)
    else:
        m.train(train)
    tot, n = 0.0, 0; P, Y = [], []
    head_fn = FREEZE_SPEC[a.arch]["head"] if freeze_early else None
    for x, y in loader:
        x, y = x.to(dev), y.to(dev)
        if freeze_early and train and a.task == "brain" and x.dim() == 4:
            flip = torch.rand(len(x), device=dev) < 0.5
            if flip.any():
                x = x.clone(); x[flip] = x[flip].flip(-1)
        with torch.set_grad_enabled(train):
            o = head_fn(m, x) if freeze_early else m(x)
            l = crit(o, y)
        if train: opt.zero_grad(); l.backward(); opt.step()
        tot += l.item() * len(x); n += len(x); P.append(o.detach().cpu()); Y.append(y.cpu())
    return tot / max(n, 1), torch.cat(P), torch.cat(Y)


for ep in range(start, a.epochs):
    t0 = time.time(); tl, _, _ = run(tr, True); vl, P, Y = run(va, False)
    acc = float((P.argmax(1) == Y).float().mean()) if task == "multiclass" else float(((torch.sigmoid(P) > .5).float() == Y).float().mean())
    hist.append({"epoch": ep + 1, "train_loss": tl, "val_loss": vl, "val_acc": acc}); print(f"epoch {ep+1}/{a.epochs} train {tl:.4f} val {vl:.4f} acc {acc:.3f} ({time.time()-t0:.0f}s)")
    torch.save({"state_dict": m.state_dict(), "opt": opt.state_dict(), "history": hist, "best": best, "epoch": ep + 1}, out.with_suffix(".last.pt"))
    if vl < best:
        best, bad = vl, 0
        thr = [0.5] * len(labels)
        if task == "multilabel":   # validation-tuned per-label thresholds (maximise F1 on the validation split)
            pr, yy = torch.sigmoid(P).numpy(), Y.numpy(); thr = []
            for j in range(len(labels)):
                cands = np.linspace(.05, .95, 19); f1 = [(2 * ((pr[:, j] > c) & (yy[:, j] == 1)).sum()) / max(((pr[:, j] > c).sum() + yy[:, j].sum()), 1) for c in cands]
                thr.append(float(cands[int(np.argmax(f1))]))
        torch.save({"arch": a.arch, "task": task, "labels": labels,
                    "dataset": "NIH ChestX-ray14" if a.task == "chest" else "Brain Tumor MRI (Kaggle)",
                    "preprocessing": MODEL_PREPROCESSING, "state_dict": m.state_dict(), "thresholds": thr, "history": hist, "seed": a.seed,
                    "quick_mode": a.quick, "trained_at": time.strftime("%Y-%m-%d"), "n_train": int((df.split == "train").sum())}, out)
        print("  saved best ->", out.name)
    else:
        bad += 1
        if bad >= a.patience: print("early stopping"); break
print("Done. Now run: python scripts/evaluate_models.py")

"""Model registry + lazy loading. A model is 'available' only if a real trained checkpoint exists.
We never fall back to random or ImageNet-only weights for medical predictions."""
import json, pickle, threading
from pathlib import Path
from .. import config
from .preprocessing import MODEL_PREPROCESSING

CHEST_LABELS = ["Atelectasis", "Cardiomegaly", "Effusion", "Infiltration", "Mass", "Nodule", "Pneumonia", "Pneumothorax",
                "Consolidation", "Edema", "Emphysema", "Fibrosis", "Pleural_Thickening", "Hernia"]

REGISTRY = [
    {"id": "chest_resnet50", "name": "ResNet50 (Chest X-ray)", "arch": "resnet50", "modality": "chest_xray", "task": "multilabel",
     "dataset": "NIH ChestX-ray14", "file": "chest_xray/resnet50.pt", "train_cmd": "python scripts/train_resnet.py --task chest"},
    {"id": "chest_vgg16", "name": "VGG16 (Chest X-ray)", "arch": "vgg16", "modality": "chest_xray", "task": "multilabel",
     "dataset": "NIH ChestX-ray14", "file": "chest_xray/vgg16.pt", "train_cmd": "python scripts/train_vgg.py --task chest"},
    {"id": "chest_vit", "name": "Vision Transformer (Chest X-ray)", "arch": "vit_b_16", "modality": "chest_xray", "task": "multilabel",
     "dataset": "NIH ChestX-ray14", "file": "chest_xray/vit.pt", "train_cmd": "python scripts/train_vit.py --task chest"},
    {"id": "brain_resnet50", "name": "ResNet50 (Brain MRI)", "arch": "resnet50", "modality": "brain_mri", "task": "multiclass",
     "dataset": "Brain Tumor MRI (Kaggle)", "file": "brain_mri/resnet50.pt", "train_cmd": "python scripts/train_resnet.py --task brain"},
    {"id": "brain_vgg16", "name": "VGG16 (Brain MRI)", "arch": "vgg16", "modality": "brain_mri", "task": "multiclass",
     "dataset": "Brain Tumor MRI (Kaggle)", "file": "brain_mri/vgg16.pt", "train_cmd": "python scripts/train_vgg.py --task brain"},
    {"id": "brain_vit", "name": "Vision Transformer (Brain MRI)", "arch": "vit_b_16", "modality": "brain_mri", "task": "multiclass",
     "dataset": "Brain Tumor MRI (Kaggle)", "file": "brain_mri/vit.pt", "train_cmd": "python scripts/train_vit.py --task brain"},
]
FUTURE = [  # modules that exist as plans/stubs only; shown honestly on the Models page
    {"id": "maskrcnn_seg", "name": "Mask R-CNN segmentation", "status": "not_implemented",
     "note": "Needs pixel-level masks. None of the permitted classification datasets ships them; Grad-CAM is NOT a segmentation mask."},
    {"id": "report_encdec", "name": "Encoder-decoder report model (BioWordVec, Open-I)", "status": "not_implemented",
     "note": "Training pipeline not yet written. Reports currently use the structured template method only."},
    {"id": "gemini_vlm", "name": "Gemini 2.5 Flash (optional VLM / zero-shot)", "status": "not_implemented",
     "note": "Optional, disabled by default; will require GEMINI_API_KEY and explicit per-scan consent."},
]
_cache, _lock = {}, threading.Lock()


def torch_available() -> bool:
    try:
        import torch  # noqa
        return True
    except Exception:
        return False


def _meta(entry) -> dict:
    p = config.MODEL_DIR / entry["file"]
    mp = p.with_suffix(".metrics.json")
    metrics = json.loads(mp.read_text()) if mp.exists() else None
    return {**entry, "weights_path": str(p.relative_to(config.ROOT)) if p.is_relative_to(config.ROOT) else str(p),
            "weights_present": p.is_file(), "evaluated": metrics is not None, "metrics": metrics,
            "status": "available" if p.is_file() else "awaiting_training",
            "gradcam_supported": entry["arch"] != "vit_b_16",
            "setup": f"1) Prepare the dataset (docs/DATASET_GUIDE.md)  2) Run: {entry['train_cmd']}  3) Run: python scripts/evaluate_models.py"}


def list_models() -> list[dict]:
    return [_meta(e) for e in REGISTRY]


def get_entry(model_id: str):
    return next((e for e in REGISTRY if e["id"] == model_id), None)


def build_arch(arch: str, n_out: int):
    import torch.nn as nn, torchvision.models as tvm
    if arch == "resnet50":
        m = tvm.resnet50(weights=None); m.fc = nn.Linear(m.fc.in_features, n_out)
    elif arch == "vgg16":
        m = tvm.vgg16(weights=None); m.classifier[6] = nn.Linear(4096, n_out)
    elif arch == "vit_b_16":
        m = tvm.vit_b_16(weights=None); m.heads.head = nn.Linear(m.heads.head.in_features, n_out)
    else:
        raise ValueError(arch)
    return m


def load_model(model_id: str):
    """Returns (model, checkpoint_dict). Raises FileNotFoundError if no trained weights."""
    entry = get_entry(model_id)
    if entry is None:
        raise KeyError(model_id)
    path = config.MODEL_DIR / entry["file"]
    if not path.exists():
        raise FileNotFoundError(f"No trained weights at {path}. Train it first: {entry['train_cmd']}")
    with _lock:
        if model_id in _cache and _cache[model_id][2] == path.stat().st_mtime:
            return _cache[model_id][0], _cache[model_id][1]
        import torch
        ck = torch.load(path, map_location="cpu", weights_only=False)
        validate_checkpoint(entry, ck)
        m = build_arch(ck["arch"], len(ck["labels"]))
        m.load_state_dict(ck["state_dict"]); m.eval()
        _cache[model_id] = (m, ck, path.stat().st_mtime)
        return m, ck


def validate_checkpoint(entry: dict, ck: dict) -> None:
    if not isinstance(ck, dict):
        raise ValueError("Checkpoint is not a model dictionary.")
    if ck.get("arch") != entry["arch"]:
        raise ValueError(f"Checkpoint architecture must be {entry['arch']}.")
    if ck.get("task") != entry["task"]:
        raise ValueError(f"Checkpoint task must be {entry['task']}.")
    labels = ck.get("labels")
    if not isinstance(labels, list) or len(labels) < 2 or any(not isinstance(label, str) or not label for label in labels):
        raise ValueError("Checkpoint labels are missing or invalid.")
    if len(set(labels)) != len(labels):
        raise ValueError("Checkpoint labels must be unique.")
    if entry["modality"] == "chest_xray" and labels != CHEST_LABELS:
        raise ValueError("Chest X-ray checkpoint labels do not match the NIH ChestX-ray14 label order.")
    if ck.get("dataset") != entry["dataset"]:
        raise ValueError(f"Checkpoint dataset must be {entry['dataset']}.")
    if ck.get("preprocessing") != MODEL_PREPROCESSING:
        raise ValueError("Checkpoint preprocessing metadata is missing or does not match the inference pipeline.")
    if not isinstance(ck.get("state_dict"), dict):
        raise ValueError("Checkpoint state_dict is missing or invalid.")
    if entry["task"] == "multilabel":
        thresholds = ck.get("thresholds")
        if not isinstance(thresholds, list) or len(thresholds) != len(labels):
            raise ValueError("Checkpoint thresholds do not match its labels.")


def model_readiness(model_id: str) -> dict:
    entry = get_entry(model_id)
    if entry is None:
        raise KeyError(model_id)
    path = config.MODEL_DIR / entry["file"]
    if not path.is_file():
        return {"ready": False, "status": "missing_weights", "message": f"No trained checkpoint at {path}."}
    try:
        load_model(model_id)
    except (EOFError, FileNotFoundError, ImportError, KeyError, OSError, pickle.UnpicklingError, RuntimeError, TypeError, ValueError) as exc:
        return {"ready": False, "status": "incompatible_weights", "message": str(exc)}
    return {"ready": True, "status": "ready", "message": None}

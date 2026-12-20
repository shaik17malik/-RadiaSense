import time
import numpy as np
from PIL import Image
from . import preprocessing as pp, model_manager as mm, gradcam as gc
from .. import config

NOTE = ("Scores are raw model outputs from a research prototype. They are NOT clinically validated disease probabilities.")


def run_analysis(img: Image.Image, model_id: str, scan_id: str) -> dict:
    """Raises FileNotFoundError when the model has no trained weights, never fabricates output."""
    import torch
    t0 = time.perf_counter()
    entry = mm.get_entry(model_id)
    model, ck = mm.load_model(model_id)
    labels, task = ck["labels"], ck["task"]
    x = torch.from_numpy(pp.to_model_array(img)).unsqueeze(0)
    with torch.no_grad():
        logits = model(x)[0]
    if task == "multilabel":
        probs = torch.sigmoid(logits).numpy()
        thr = np.array(ck.get("thresholds") or [0.5] * len(labels))
    else:
        probs = torch.softmax(logits, 0).numpy()
        thr = np.full(len(labels), 0.0)
    preds = []
    for i, l in enumerate(labels):
        score, t = float(probs[i]), float(thr[i])
        if task == "multilabel":
            status = "positive" if score >= t + config.UNCERTAIN_BAND else "uncertain" if abs(score - t) < config.UNCERTAIN_BAND else "negative"
        else:
            status = "top" if i == int(probs.argmax()) else "other"
        preds.append({"label": l, "score": round(score, 4), "threshold": round(t, 3) if task == "multilabel" else None, "status": status})
    preds.sort(key=lambda p: -p["score"])
    top = preds[0]
    top_idx = labels.index(top["label"])
    if task == "multiclass" and top["score"] < 0.6:
        top = {**top, "status": "uncertain"}
    result = {"model_id": model_id, "model_name": entry["name"], "arch": entry["arch"], "task": task, "modality": entry["modality"],
              "trained_at": ck.get("trained_at"), "predictions": preds, "top": top, "score_note": NOTE,
              "positives": [p["label"] for p in preds if p["status"] == "positive"] if task == "multilabel" else
                           ([top["label"]] if top["status"] != "uncertain" else []),
              "uncertain": [p["label"] for p in preds if p["status"] == "uncertain"],
              "gradcam": {"available": False}, "segmentation": {"available": False, "reason": "Segmentation model not trained (no pixel-level masks in the permitted datasets)."}}
    if entry["arch"] != "vit_b_16":
        cam = gc.grad_cam(model, entry["arch"], x, top_idx)
        gray = pp.display_array(img)
        out = config.OUTPUT_DIR / "heatmaps"
        Image.fromarray(gray, "L").save(out / f"{scan_id}_preprocessed.png")
        gc.colorize(cam).save(out / f"{scan_id}_heatmap.png")
        gc.overlay(gray, cam).save(out / f"{scan_id}_overlay.png")
        result["gradcam"] = {"available": True, "target_class": top["label"],
                             "explanation": "Red/yellow = regions that pushed the model's score for the target class up more; blue = weaker influence. "
                                            "This is NOT a tumor boundary or confirmation of disease."}
    else:
        result["gradcam"] = {"available": False, "reason": "Grad-CAM is implemented for CNNs only; ViT attention rollout is not implemented yet."}
    result["latency_ms"] = round((time.perf_counter() - t0) * 1000, 1)
    return result

"""Method 1: structured preliminary report built strictly from stored model output. No treatment advice, no invented findings."""
from .. import db, config

DISCLAIMER = ("RadiaSense is an educational research prototype. It is not clinically validated, not a medical device, and must not be used "
              "for diagnosis or treatment decisions. All content requires review by a qualified radiologist.")


def build_report(scan: dict, result: dict, report_id: str) -> dict:
    mod = "Chest X-ray" if scan["modality"] == "chest_xray" else "Brain MRI"
    pos, unc = result.get("positives", []), result.get("uncertain", [])
    findings = [f"{p['label']}: model score {p['score']:.2f}" + (f" (threshold {p['threshold']})" if p.get("threshold") is not None else "")
                for p in result["predictions"][:5]]
    if result["task"] == "multilabel":
        impression = ("Model flags: " + ", ".join(pos) + ".") if pos else "No pathology scored above its validation threshold."
        if unc:
            impression += " Borderline (uncertain) scores: " + ", ".join(unc) + "."
    else:
        t = result["top"]
        impression = (f"Highest-scoring category: {t['label']} ({t['score']:.2f})." if t["status"] != "uncertain"
                      else f"Low-confidence result; highest-scoring category was {t['label']} ({t['score']:.2f}). Treat as uncertain.")
    g = result.get("gradcam", {})
    return {"report_id": report_id, "scan_id": scan["id"], "patient_ref": scan.get("patient_ref"), "generated_at": db.now(),
            "modality": mod, "model": f"{result['model_name']} (trained {result.get('trained_at') or 'unknown'})",
            "image_quality": scan.get("quality"), "findings": findings, "score_note": result["score_note"],
            "explainability": (f"Grad-CAM generated for '{g.get('target_class')}'. " + g.get("explanation", "")) if g.get("available") else
                              f"Grad-CAM not available: {g.get('reason', 'n/a')}",
            "segmentation": "Not performed (no validated segmentation model).", "impression": impression,
            "limitations": "Model trained on public research datasets only; no external validation; performance on other scanners/populations is unknown.",
            "disclaimer": DISCLAIMER}

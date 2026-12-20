"""First-run checklist: shows exactly what is ready and what still needs setup."""
import importlib, shutil
from _common import ROOT
from backend import config
from backend.services import model_manager as mm
ok = lambda b: "OK     " if b else "MISSING"
print("== Python packages ==")
for p in ["fastapi", "uvicorn", "PIL", "numpy", "jwt", "reportlab", "torch", "torchvision", "pandas", "sklearn", "matplotlib"]:
    try: importlib.import_module(p); print(ok(1), p)
    except Exception: print(ok(0), p)
print("== Tools =="); print(ok(shutil.which("node")), "node"); print(ok(shutil.which("npm")), "npm")
print("== Dataset folders ==")
for d in ["nih_chestxray14", "brain_tumor_mri", "covid19_radiography", "openi"]:
    r = config.DATASET_DIR / "raw" / d; print(ok(r.exists() and any(r.rglob("*.*"))), d)
print("== Trained models (the app shows 'awaiting training' for MISSING ones) ==")
for m in mm.list_models(): print(ok(m["weights_present"]), m["id"], "| evaluated:", m["evaluated"])
print("== Database =="); print(ok(config.DB_PATH.exists()), config.DB_PATH)

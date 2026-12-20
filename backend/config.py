"""Central configuration. Everything can be overridden with environment variables (.env.example)."""
import os, secrets
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.getenv("RADIASENSE_DB", ROOT / "data" / "radiasense.db"))
UPLOAD_DIR = Path(os.getenv("RADIASENSE_UPLOADS", ROOT / "data" / "uploads"))
OUTPUT_DIR = Path(os.getenv("RADIASENSE_OUTPUTS", ROOT / "outputs"))
MODEL_DIR = Path(os.getenv("RADIASENSE_MODEL_DIR", ROOT / "trained_models"))
DATASET_DIR = Path(os.getenv("RADIASENSE_DATASETS", ROOT / "datasets"))
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "15"))
CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")]
SEED_DEMO_USERS = os.getenv("SEED_DEMO_USERS", "1") == "1"
TOKEN_HOURS = int(os.getenv("TOKEN_HOURS", "8"))
UNCERTAIN_BAND = float(os.getenv("UNCERTAIN_BAND", "0.10"))  # scores this close to the threshold are flagged uncertain
APP_VERSION = "0.1.0"


def _secret() -> str:
    env = os.getenv("SECRET_KEY")
    if env:
        return env
    # No key configured: create one once and keep it locally (never committed, see .gitignore)
    f = ROOT / "data" / ".secret_key"
    f.parent.mkdir(parents=True, exist_ok=True)
    if not f.exists():
        f.write_text(secrets.token_hex(32))
    return f.read_text().strip()


SECRET_KEY = _secret()
for _d in (UPLOAD_DIR, OUTPUT_DIR / "heatmaps", OUTPUT_DIR / "reports", OUTPUT_DIR / "segmentation", DB_PATH.parent):
    _d.mkdir(parents=True, exist_ok=True)

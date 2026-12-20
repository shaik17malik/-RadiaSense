import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
RAW, PROC, META = ROOT / "datasets" / "raw", ROOT / "datasets" / "processed", ROOT / "datasets" / "metadata"
IMG_EXT = {".jpg", ".jpeg", ".png"}

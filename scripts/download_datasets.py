"""Downloads what can legally/automatically be downloaded. Never fakes success.
Brain Tumor MRI + COVID-19 Radiography: Kaggle CLI (needs a free Kaggle API token at %USERPROFILE%\\.kaggle\\kaggle.json).
NIH ChestX-ray14 and Open-I: large manual downloads, see docs/DATASET_GUIDE.md."""
import shutil, subprocess
from _common import RAW

KAGGLE = {"brain_tumor_mri": "masoudnickparvar/brain-tumor-mri-dataset", "covid19_radiography": "tawsifurrahman/covid19-radiography-database"}

if not shutil.which("kaggle"):
    print("Kaggle CLI not found. Run: pip install kaggle   then place kaggle.json in your .kaggle folder (see docs/DATASET_GUIDE.md).")
else:
    for folder, slug in KAGGLE.items():
        dest = RAW / folder; dest.mkdir(parents=True, exist_ok=True)
        print(f"Downloading {slug} -> {dest}")
        r = subprocess.run(["kaggle", "datasets", "download", "-d", slug, "-p", str(dest)])
        print("  OK" if r.returncode == 0 else f"  FAILED (exit {r.returncode}). Check credentials / accept dataset terms on kaggle.com")
print("\nManual datasets: NIH ChestX-ray14 -> datasets/raw/nih_chestxray14/ ; Open-I -> datasets/raw/openi/ (instructions: docs/DATASET_GUIDE.md)")

# Dataset guide
RadiaSense does not ship or download medical images automatically. Obtain datasets yourself, comply with their licences and terms, and place them at the paths below.

| Dataset | Source | Expected folder |
|---|---|---|
| Brain Tumor MRI | https://www.kaggle.com/datasets/masoudnickparvar/brain-tumor-mri-dataset | `datasets/raw/brain_tumor_mri/Training/<class>/` and `datasets/raw/brain_tumor_mri/Testing/<class>/` |
| NIH ChestX-ray14 | https://nihcc.app.box.com/v/ChestXray-NIHCC | `datasets/raw/nih_chestxray14/`, with `Data_Entry_2017.csv` and extracted PNG images |
| COVID-19 Radiography | https://www.kaggle.com/datasets/tawsifurrahman/covid19-radiography-database | `datasets/raw/covid19_radiography/` |
| Open-I | https://openi.nlm.nih.gov/ | `datasets/raw/openi/` (reserved for the not-yet-implemented report-training module) |

## Steps
1. `python scripts/validate_datasets.py` — validates available images and writes summaries under `datasets/metadata/`; missing datasets are reported and skipped.
2. `python scripts/prepare_datasets.py --task brain` (or `--task chest`; add `--subset 2000` for a small reproducible subset). Chest uses **patient-level** splits (no patient in two splits); brain removes training images that are exact duplicates of test images.
3. `python scripts/run_eda.py` — charts in `outputs/eda/`.

Check licences/terms on each dataset page before reuse. Do not publish the raw datasets in GitHub.

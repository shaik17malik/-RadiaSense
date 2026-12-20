# RadiaSense — Explainable Diagnostic Imaging Assistant for X-Ray & MRI
*Intelligent Imaging. Explainable Insights.*

> **Educational research prototype. Not clinically validated, not a medical device, not HIPAA-certified.** It analyses existing images only.

React + Vite frontend, FastAPI backend, SQLite, PyTorch (ResNet50 / VGG16 / ViT), real Grad-CAM, structured preliminary reports with PDF export and a human-review workflow.

## Working in v0.1 (honest table: docs/STATUS.md)
Login/roles (server-side), dashboard from real DB stats, upload + validation, inference with **trained** checkpoints, Grad-CAM (CNNs), scan history (search/filters/pagination), report generation / review / PDF / print, model & dataset status pages (computed from disk), admin monitoring + audit log, light/dark theme.

## NOT included
No datasets, **no trained models** (you train them), Mask R-CNN segmentation, learned report model, Gemini/zero-shot, ViT explainability, AWS wiring. The UI says so where relevant instead of showing fake output.

## Quick start (Windows)
1. Install Python 3.10–3.12 and Node.js 18+.
2. Run `setup.bat` (first run downloads PyTorch; several minutes).
3. Run `start.bat` → http://localhost:5173 (API docs: http://localhost:8000/docs).
   Demo logins (local only): `radiologist@radiasense.local / Demo@1234`, `admin@radiasense.local / Admin@1234`.
4. `stop.bat` stops only what start.bat launched.
> The .bat files were written without Windows access and are **untested**. If one fails, use the manual commands.

### Manual
```
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python scripts/initialize_database.py
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
# second terminal
cd frontend
npm install
npm run dev
```
Backend URL is set once in `frontend/.env` (`VITE_API_URL`).

## Get a working model (required before analysis works)
```
python scripts/verify_setup.py
python scripts/download_datasets.py            # or place data manually: docs/DATASET_GUIDE.md
python scripts/prepare_datasets.py --task brain
python scripts/train_resnet.py --task brain --quick   # pipeline check; real run: --epochs 8
python scripts/evaluate_models.py              # fills Model Performance page
```

For dataset source links, expected folder paths, licensing reminders, and validation details, see [docs/DATASET_GUIDE.md](docs/DATASET_GUIDE.md).

## Tests
`python -m pytest tests` — isolated temp DB; inference tests use a random-weight checkpoint **only to verify plumbing**.

## Design note
Your PDF, screenshot and RadiaSense.html were not available when this was built. The UI follows the colors/dimensions in your prompt (sidebar 232px, top bar 66px, given light/dark palettes; unspecified colors are my choice).

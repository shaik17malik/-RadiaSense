import os, sys, tempfile, io
from pathlib import Path
import pytest
TMP = Path(tempfile.mkdtemp(prefix="radiasense_test_"))
os.environ.update(RADIASENSE_DB=str(TMP / "t.db"), RADIASENSE_UPLOADS=str(TMP / "up"), RADIASENSE_OUTPUTS=str(TMP / "out"),
                  RADIASENSE_MODEL_DIR=str(TMP / "models"), SECRET_KEY="test-secret", SEED_DEMO_USERS="1")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fastapi.testclient import TestClient
from PIL import Image
import numpy as np
from backend.services.preprocessing import MODEL_PREPROCESSING


@pytest.fixture(scope="session")
def client():
    from backend.main import app
    with TestClient(app) as c:
        yield c


def _login(client, email, pw):
    r = client.post("/api/auth/login", json={"email": email, "password": pw}); assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["access_token"]}


@pytest.fixture(scope="session")
def rad(client): return _login(client, "radiologist@radiasense.local", "Demo@1234")
@pytest.fixture(scope="session")
def admin(client): return _login(client, "admin@radiasense.local", "Admin@1234")


def png_bytes(size=256, color=False, flat=False):
    rng = np.random.default_rng(0)
    a = np.full((size, size), 120, np.uint8) if flat else (rng.normal(110, 40, (size, size)).clip(0, 255)).astype(np.uint8)
    img = Image.fromarray(np.stack([a, (255 - a) if color else a, a[::-1] if color else a], -1) if color else a)
    b = io.BytesIO(); img.save(b, "PNG"); return b.getvalue()


@pytest.fixture(scope="session")
def test_checkpoint():
    """PIPELINE-TEST ONLY: random-weight checkpoint in a temp dir to verify inference/Grad-CAM plumbing. Never shipped or used by the app."""
    torch = pytest.importorskip("torch")
    from backend.services.model_manager import build_arch
    d = TMP / "models" / "brain_mri"; d.mkdir(parents=True, exist_ok=True)
    labels = ["glioma", "meningioma", "notumor", "pituitary"]
    m = build_arch("resnet50", 4)
    torch.save({"arch": "resnet50", "task": "multiclass", "labels": labels, "dataset": "Brain Tumor MRI (Kaggle)",
                "preprocessing": MODEL_PREPROCESSING, "state_dict": m.state_dict(), "thresholds": [.5] * 4,
                "trained_at": "TEST-FIXTURE"}, d / "resnet50.pt")
    return d / "resnet50.pt"

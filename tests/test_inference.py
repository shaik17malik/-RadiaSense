import pytest
from conftest import png_bytes
pytest.importorskip("torch")

def _analyze(client, h):
    return client.post("/api/scans/analyze", headers=h, files={"file": ("s.png", png_bytes(), "image/png")},
                       data={"modality": "brain_mri", "model_id": "brain_resnet50", "patient_ref": "P-001"})

def test_full_pipeline_with_fixture(client, rad, admin, test_checkpoint):
    r = _analyze(client, rad); assert r.status_code == 200, r.text
    s = r.json(); res = s["result"]
    assert abs(sum(p["score"] for p in res["predictions"]) - 1) < 1e-2          # softmax sums to 1
    assert res["gradcam"]["available"]
    for kind in ("original", "preprocessed", "heatmap", "overlay"):
        assert client.get(f"/api/scans/{s['id']}/image/{kind}", headers=rad).headers["content-type"] == "image/png"
    # ownership enforced: another radiologist cannot see it, admin can
    created = client.post("/api/users", headers=admin, json={
        "email": "other@user.org", "name": "Other", "password": "Passw0rd!", "role": "radiologist"
    })
    assert created.status_code == 201, created.text
    oh = {"Authorization": "Bearer " + client.post("/api/auth/login", json={"email": "other@user.org", "password": "Passw0rd!"}).json()["access_token"]}
    assert client.get(f"/api/scans/{s['id']}", headers=oh).status_code == 404
    assert client.get(f"/api/scans/{s['id']}", headers=admin).status_code == 200

def test_sequential_scans_independent(client, rad, test_checkpoint):
    ids = {_analyze(client, rad).json()["id"] for _ in range(3)}; assert len(ids) == 3

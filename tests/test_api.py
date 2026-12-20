from conftest import png_bytes
def up(client, h, data, name="s.png", modality="brain_mri", model="brain_resnet50"):
    return client.post("/api/scans/analyze", headers=h, files={"file": (name, data, "image/png")}, data={"modality": modality, "model_id": model})

def test_models_listed(client, rad):
    r = client.get("/api/models", headers=rad).json(); assert len(r["models"]) == 6 and len(r["planned"]) == 3
def test_invalid_file_rejected(client, rad):
    assert up(client, rad, b"garbage").status_code == 422
    assert up(client, rad, b"x", name="a.txt").status_code == 422
def test_incompatible_model(client, rad):
    assert up(client, rad, png_bytes(), model="chest_resnet50").status_code == 422
def test_missing_model_gives_409_not_fake_prediction(client, rad):
    r = up(client, rad, png_bytes(), model="brain_vgg16"); assert r.status_code in (409, 503)
    if r.status_code == 409: assert r.json()["detail"]["code"] == "model_missing"

def test_model_readiness_checks_missing_compatible_and_incompatible(client, rad, test_checkpoint):
    missing = client.get("/api/models/chest_resnet50/readiness", headers=rad)
    assert missing.status_code == 200 and missing.json()["status"] == "missing_weights"

    ready = client.get("/api/models/brain_resnet50/readiness", headers=rad)
    assert ready.status_code == 200 and ready.json()["ready"] is True

    import torch
    from backend import config
    bad_path = config.MODEL_DIR / "brain_mri" / "vit.pt"
    checkpoint = torch.load(test_checkpoint, map_location="cpu", weights_only=False)
    checkpoint["arch"] = "vit_b_16"
    checkpoint["preprocessing"] = {**checkpoint["preprocessing"], "image_size": 256}
    torch.save(checkpoint, bad_path)
    try:
        incompatible = client.get("/api/models/brain_vit/readiness", headers=rad)
        assert incompatible.status_code == 200
        assert incompatible.json()["ready"] is False
        assert "preprocessing metadata" in incompatible.json()["message"]
    finally:
        bad_path.unlink(missing_ok=True)
def test_dashboard_stats_real(client, rad):
    s = client.get("/api/dashboard/stats", headers=rad).json(); assert s["total_scans"] >= 0 and s["models_total"] == 6
def test_system_status(client, rad): assert client.get("/api/system/status", headers=rad).json()["api"] == "ok"
def test_segmentation_honest(client, rad): assert client.get("/api/scans/SCN-NOPE/segmentation", headers=rad).status_code == 404

import pytest
pytest.importorskip("torch")
from conftest import png_bytes

def test_report_review_pdf(client, rad, test_checkpoint):
    s = client.post("/api/scans/analyze", headers=rad, files={"file": ("s.png", png_bytes(), "image/png")},
                    data={"modality": "brain_mri", "model_id": "brain_resnet50"}).json()
    r = client.post("/api/reports/generate", headers=rad, json={"scan_id": s["id"]}); assert r.status_code == 201
    rep = r.json(); assert rep["review_status"] == "pending_review" and rep["reviewed_at"] is None   # never auto-reviewed
    assert "disclaimer" in rep["content"]
    pdf = client.get(f"/api/reports/{rep['id']}/download", headers=rad); assert pdf.content[:4] == b"%PDF"
    rv = client.patch(f"/api/reports/{rep['id']}/review", headers=rad, json={"status": "approved", "comment": "ok"}).json()
    assert rv["review_status"] == "approved" and rv["reviewed_at"]
    assert client.patch(f"/api/reports/{rep['id']}/review", headers=rad, json={"status": "bogus"}).status_code == 422
    assert client.get("/api/scans", headers=rad).json()["total"] >= 1

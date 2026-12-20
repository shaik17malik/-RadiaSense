def test_notifications_and_history_filters(client, rad):
    assert isinstance(client.get("/api/notifications", headers=rad).json(), list)
    r = client.get("/api/scans?modality=chest_xray&page=1&page_size=5", headers=rad).json(); assert r["total"] == 0

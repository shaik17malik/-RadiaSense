def test_health(client): assert client.get("/health").json()["status"] == "ok"
def test_login_bad(client): assert client.post("/api/auth/login", json={"email": "x@y.z", "password": "nope"}).status_code == 401
def test_me_requires_token(client): assert client.get("/api/auth/me").status_code == 401
def test_me(client, rad): assert client.get("/api/auth/me", headers=rad).json()["role"] == "radiologist"
def test_register_and_duplicate(client):
    b = {"email": "new@user.org", "name": "New User", "password": "Passw0rd!"}
    assert client.post("/api/auth/register", json=b).status_code == 404
def test_weak_password_rejected(client):
    assert client.post("/api/auth/register", json={"email": "a@b.co", "name": "Abc", "password": "short"}).status_code == 404
def test_role_enforced_backend(client, rad, admin):
    assert client.get("/api/audit-logs", headers=rad).status_code == 403
    assert client.get("/api/users", headers=rad).status_code == 403
    assert client.get("/api/audit-logs", headers=admin).status_code == 200

def test_admin_can_create_radiologist_and_admin(client, rad, admin):
    for role in ("radiologist", "admin"):
        b = {"email": f"{role}-created@local.test", "name": f"Created {role}", "password": "Passw0rd!", "role": role}
        r = client.post("/api/users", headers=admin, json=b)
        assert r.status_code == 201, r.text
        assert r.json()["role"] == role
    assert client.post("/api/users", headers=rad, json={
        "email": "blocked@local.test", "name": "Blocked", "password": "Passw0rd!", "role": "radiologist"
    }).status_code == 403
    assert client.post("/api/users", json={
        "email": "signedout@local.test", "name": "Signed Out", "password": "Passw0rd!", "role": "admin"
    }).status_code == 401

def test_new_admin_and_radiologist_can_sign_in(client):
    for role in ("radiologist", "admin"):
        r = client.post("/api/auth/login", json={"email": f"{role}-created@local.test", "password": "Passw0rd!"})
        assert r.status_code == 200, r.text
        assert r.json()["user"]["role"] == role

def test_change_password_validation(client, rad):
    wrong = client.post("/api/auth/change-password", headers=rad, json={
        "current_password": "WrongPassword!", "new_password": "NewPassw0rd!"
    })
    assert wrong.status_code == 400
    weak = client.post("/api/auth/change-password", headers=rad, json={
        "current_password": "Demo@1234", "new_password": "short"
    })
    assert weak.status_code == 422
    changed = client.post("/api/auth/change-password", headers=rad, json={
        "current_password": "Demo@1234", "new_password": "NewPassw0rd!"
    })
    assert changed.status_code == 200
    assert client.post("/api/auth/login", json={"email": "radiologist@radiasense.local", "password": "Demo@1234"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "radiologist@radiasense.local", "password": "NewPassw0rd!"}).status_code == 200
    restored = client.post("/api/auth/change-password", headers=rad, json={
        "current_password": "NewPassw0rd!", "new_password": "Demo@1234"
    })
    assert restored.status_code == 200

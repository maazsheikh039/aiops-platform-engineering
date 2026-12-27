def test_register_success(client):
    resp = client.post("/api/v1/auth/register", json={"username": "carol", "password": "carolpass1"})
    body = resp.get_json()
    assert resp.status_code == 201
    assert body["role"] == "user"
    assert "password" not in body and "password_hash" not in body


def test_register_duplicate_conflict(client):
    payload = {"username": "dave", "password": "davepass12"}
    client.post("/api/v1/auth/register", json=payload)
    assert client.post("/api/v1/auth/register", json=payload).status_code == 409


def test_register_short_password_rejected(client):
    resp = client.post("/api/v1/auth/register", json={"username": "erin", "password": "short"})
    assert resp.status_code == 422
    assert "password" in resp.get_json()["messages"]


def test_login_bad_credentials(client):
    resp = client.post("/api/v1/auth/login", json={"username": "nobody", "password": "whatever1"})
    assert resp.status_code == 401


def test_me_with_token(client, user_token, auth):
    resp = client.get("/api/v1/auth/me", headers=auth(user_token))
    assert resp.status_code == 200
    assert resp.get_json()["username"] == "bob"


def test_me_without_token(client):
    assert client.get("/api/v1/auth/me").status_code == 401


def test_refresh_token_flow_and_access_rejected(client):
    client.post("/api/v1/auth/register", json={"username": "frank", "password": "frankpass1"})
    login_resp = client.post("/api/v1/auth/login", json={"username": "frank", "password": "frankpass1"})
    assert login_resp.status_code == 200
    tokens = login_resp.get_json()
    assert "refresh_token" in tokens

    # Using an access token on /refresh must fail with 422
    bad_refresh = client.post(
        "/api/v1/auth/refresh",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert bad_refresh.status_code == 422

    # Using the refresh token returns a new access token
    ok_refresh = client.post(
        "/api/v1/auth/refresh",
        headers={"Authorization": f"Bearer {tokens['refresh_token']}"},
    )
    assert ok_refresh.status_code == 200
    new_access = ok_refresh.get_json()["access_token"]
    me_resp = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {new_access}"})
    assert me_resp.status_code == 200
    assert me_resp.get_json()["username"] == "frank"


def test_logout_revokes_token_on_me(client):
    client.post("/api/v1/auth/register", json={"username": "grace", "password": "gracepass1"})
    login_resp = client.post("/api/v1/auth/login", json={"username": "grace", "password": "gracepass1"})
    access = login_resp.get_json()["access_token"]
    headers = {"Authorization": f"Bearer {access}"}

    assert client.get("/api/v1/auth/me", headers=headers).status_code == 200
    logout_resp = client.delete("/api/v1/auth/logout", headers=headers)
    assert logout_resp.status_code == 200

    revoked_resp = client.get("/api/v1/auth/me", headers=headers)
    assert revoked_resp.status_code == 401
    assert revoked_resp.get_json() == {"msg": "Token has been revoked"}

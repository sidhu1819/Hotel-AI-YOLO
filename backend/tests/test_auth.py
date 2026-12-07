from tests.conftest import ADMIN_EMAIL, ADMIN_PASSWORD, API


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_login_returns_token_and_user(client):
    response = client.post(
        f"{API}/auth/login",
        data={"username": ADMIN_EMAIL, "password": ADMIN_PASSWORD},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["user"]["role"] == "admin"


def test_login_rejects_wrong_password(client):
    response = client.post(
        f"{API}/auth/login",
        data={"username": ADMIN_EMAIL, "password": "wrong-password"},
    )
    assert response.status_code == 401


def test_me_returns_current_user(client, admin_headers):
    response = client.get(f"{API}/auth/me", headers=admin_headers)
    assert response.status_code == 200
    assert response.json()["email"] == ADMIN_EMAIL


def test_protected_route_requires_token(client):
    assert client.get(f"{API}/tables").status_code == 401
    assert client.get(f"{API}/tables", headers={"Authorization": "Bearer nope"}).status_code == 401

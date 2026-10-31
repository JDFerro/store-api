from datetime import UTC

import pytest

pytestmark = pytest.mark.integration

LOGIN = "/api/v1/auth/login"


def test_protected_resource_without_token_is_401(client):
    response = client.get("/api/v1/products")
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_login_returns_a_bearer_token(client):
    response = client.post(LOGIN, data={"username": "juan", "password": "Customer123!"})
    body = response.json()
    assert response.status_code == 200
    assert body["token_type"] == "bearer" and body["expires_in_minutes"] == 15 and body["access_token"]


def test_failed_logins_share_a_generic_message(client):
    wrong = client.post(LOGIN, data={"username": "juan", "password": "bad"})
    unknown = client.post(LOGIN, data={"username": "ghost", "password": "bad"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json() == {"detail": "Invalid credentials"}


def test_me_returns_the_owner_of_the_token(client, juan):
    assert client.get("/api/v1/auth/me", headers=juan).json() == {"username": "juan", "role": "customer"}


def test_register_always_creates_a_customer_even_if_a_role_is_sent(client):
    response = client.post(
        "/api/v1/auth/register", json={"username": "intruder", "password": "Password123", "role": "admin"}
    )
    assert response.status_code == 201 and response.json()["role"] == "customer"
    token = client.post(LOGIN, data={"username": "intruder", "password": "Password123"}).json()[
        "access_token"
    ]
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).json()
    assert me["role"] == "customer"


def test_register_rejects_duplicates_and_invalid_input(client):
    payload = {"username": "newuser", "password": "Password123"}
    assert client.post("/api/v1/auth/register", json=payload).status_code == 201
    assert client.post("/api/v1/auth/register", json=payload).status_code == 409
    assert (
        client.post("/api/v1/auth/register", json={"username": "a b", "password": "Password123"}).status_code
        == 422
    )
    assert (
        client.post("/api/v1/auth/register", json={"username": "okname", "password": "short"}).status_code
        == 422
    )
    too_long_in_bytes = {"username": "okname", "password": "ñ" * 40}
    assert client.post("/api/v1/auth/register", json=too_long_in_bytes).status_code == 400


def test_account_locks_after_repeated_failures_even_with_the_right_password(client):
    for _ in range(5):
        client.post(LOGIN, data={"username": "maria", "password": "wrong"})
    response = client.post(LOGIN, data={"username": "maria", "password": "Customer456!"})
    assert response.status_code == 429
    assert int(response.headers["retry-after"]) > 0


def test_sql_injection_payload_does_not_log_in(client):
    response = client.post(LOGIN, data={"username": "admin' --", "password": "anything"})
    assert response.status_code == 401


def test_tampered_tokens_are_rejected(client):
    from datetime import datetime, timedelta

    import jwt

    future = datetime.now(UTC) + timedelta(hours=1)
    past = datetime.now(UTC) - timedelta(minutes=1)
    forged = jwt.encode(
        {"sub": "admin", "exp": future}, "another-key-with-more-than-32-bytes-for-test!", algorithm="HS256"
    )
    unsigned = jwt.encode({"sub": "admin", "exp": future}, key=None, algorithm="none")
    from tests.conftest import TEST_JWT_SECRET

    expired = jwt.encode({"sub": "juan", "exp": past}, TEST_JWT_SECRET, algorithm="HS256")
    for token in (forged, unsigned, expired, "garbage"):
        response = client.get("/api/v1/admin/users", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 401


def test_a_token_stops_working_when_its_user_is_deleted(client, settings):
    client.post("/api/v1/auth/register", json={"username": "temp_user", "password": "Password123"})
    token = client.post(LOGIN, data={"username": "temp_user", "password": "Password123"}).json()[
        "access_token"
    ]
    headers = {"Authorization": f"Bearer {token}"}
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 200
    with client.app.state.container.db.cursor(commit=True) as cursor:
        cursor.execute("DELETE FROM users WHERE username = 'temp_user'")
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401

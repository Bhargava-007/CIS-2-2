import uuid
from datetime import UTC, datetime, timedelta

import jwt
from app.core.config import get_settings
from app.core.rate_limit import auth_rate_limiter
from app.core.security import SESSION_COOKIE_NAME
from fastapi.testclient import TestClient


def test_register_and_me(client: TestClient) -> None:
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": "Aarav@Example.com",
            "display_name": "Aarav Kulkarni",
            "password": "strong-password-123",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["email"] == "aarav@example.com"
    assert data["display_name"] == "Aarav Kulkarni"
    assert SESSION_COOKIE_NAME in resp.cookies

    me_resp = client.get("/api/v1/auth/me")
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == "aarav@example.com"


def test_register_duplicate_email(client: TestClient) -> None:
    payload = {
        "email": "dup@example.com",
        "display_name": "First User",
        "password": "strong-password-123",
    }
    assert client.post("/api/v1/auth/register", json=payload).status_code == 201
    dup = client.post("/api/v1/auth/register", json=payload)
    assert dup.status_code == 409
    assert dup.json()["error"]["code"] == "EMAIL_ALREADY_EXISTS"


def test_login_success_and_wrong_password(client: TestClient) -> None:
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "meera@example.com",
            "display_name": "Meera Nair",
            "password": "correct-password-99",
        },
    )
    client.post("/api/v1/auth/logout")

    bad = client.post(
        "/api/v1/auth/login",
        json={"email": "meera@example.com", "password": "wrong-password"},
    )
    assert bad.status_code == 401
    assert bad.json()["error"]["code"] == "INVALID_CREDENTIALS"

    ok = client.post(
        "/api/v1/auth/login",
        json={"email": "meera@example.com", "password": "correct-password-99"},
    )
    assert ok.status_code == 200
    assert ok.json()["display_name"] == "Meera Nair"
    assert client.get("/api/v1/auth/me").status_code == 200


def test_logout_clears_session(client: TestClient) -> None:
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "rohan@example.com",
            "display_name": "Rohan Shah",
            "password": "strong-password-123",
        },
    )
    assert client.get("/api/v1/auth/me").status_code == 200
    logout_resp = client.post("/api/v1/auth/logout")
    assert logout_resp.status_code == 204
    me_after = client.get("/api/v1/auth/me")
    assert me_after.status_code == 401
    assert me_after.json()["error"]["code"] == "UNAUTHORIZED"


def test_invalid_and_expired_token(client: TestClient) -> None:
    client.cookies.set(SESSION_COOKIE_NAME, "not-a-valid-jwt")
    invalid = client.get("/api/v1/auth/me")
    assert invalid.status_code == 401
    assert invalid.json()["error"]["code"] == "INVALID_TOKEN"

    settings = get_settings()
    expired_payload = {
        "sub": str(uuid.uuid4()),
        "iat": int((datetime.now(UTC) - timedelta(hours=2)).timestamp()),
        "exp": int((datetime.now(UTC) - timedelta(hours=1)).timestamp()),
    }
    expired_token = jwt.encode(
        expired_payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm
    )
    client.cookies.set(SESSION_COOKIE_NAME, expired_token)
    expired = client.get("/api/v1/auth/me")
    assert expired.status_code == 401
    assert expired.json()["error"]["code"] == "TOKEN_EXPIRED"


def test_auth_rate_limiting(client: TestClient) -> None:
    for _ in range(auth_rate_limiter.max_requests):
        resp = client.post(
            "/api/v1/auth/login",
            json={"email": "nobody@example.com", "password": "password"},
        )
        assert resp.status_code == 401

    limited = client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@example.com", "password": "password"},
    )
    assert limited.status_code == 429
    assert limited.json()["error"]["code"] == "RATE_LIMITED"

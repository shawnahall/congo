import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from sqlalchemy import func, select

from app.auth import tokens
from app.config import settings
from app.models import User

private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture(autouse=True)
def fake_keycloak(monkeypatch):
    monkeypatch.setattr(
        tokens, "get_signing_key", lambda token: private_key.public_key()
    )


def auth_header(**overrides):
    claims = {
        "sub": "user-a",
        "email": "a@example.com",
        "name": "Test Shopper",
        "iss": settings.keycloak_issuer,
        "aud": settings.keycloak_audience,
        "exp": int(time.time()) + 60,
    } | overrides
    token = jwt.encode(claims, private_key, algorithm="RS256")
    return {"Authorization": f"Bearer {token}"}


def test_me_creates_user_once(client, db):
    first = client.get("/me", headers=auth_header())
    second = client.get("/me", headers=auth_header())
    assert first.status_code == 200
    assert first.json()["id"] == second.json()["id"]
    assert db.scalar(select(func.count()).select_from(User)) == 1


@pytest.mark.parametrize(
    "overrides",
    [{"exp": 0}, {"aud": "account"}, {"iss": "http://wrong"}],
)
def test_rejects_bad_token(client, overrides):
    assert client.get("/me", headers=auth_header(**overrides)).status_code == 401


def test_rejects_missing_token(client):
    assert client.get("/me").status_code == 401


def test_rejects_duplicate_email(client):
    client.get("/me", headers=auth_header())
    response = client.get("/me", headers=auth_header(sub="user-b"))
    assert response.status_code == 409

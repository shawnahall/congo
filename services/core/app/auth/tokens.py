from typing import Any

import jwt
from jwt import PyJWKClient

from app.config import settings

jwks_client = PyJWKClient(settings.keycloak_jwks_url, timeout=5)


def get_signing_key(token: str) -> Any:
    return jwks_client.get_signing_key_from_jwt(token).key


def decode_access_token(token: str) -> dict[str, Any]:
    return jwt.decode(
        token,
        get_signing_key(token),
        algorithms=["RS256"],
        audience=settings.keycloak_audience,
        issuer=settings.keycloak_issuer,
        options={"require": ["exp", "iss", "aud", "sub"]},
    )

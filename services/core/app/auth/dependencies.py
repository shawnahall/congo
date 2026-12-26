from typing import Annotated, Any

from fastapi import Depends, HTTPException
from fastapi.security import OAuth2AuthorizationCodeBearer
from jwt import PyJWKClientConnectionError, PyJWTError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.auth.tokens import decode_access_token
from app.config import settings
from app.db import DbSession
from app.models import User

oidc_url = f"{settings.keycloak_issuer}/protocol/openid-connect"
bearer = OAuth2AuthorizationCodeBearer(
    authorizationUrl=f"{oidc_url}/auth",
    tokenUrl=f"{oidc_url}/token",
    auto_error=False,
)


def unauthorized() -> HTTPException:
    return HTTPException(401, "Not authenticated", {"WWW-Authenticate": "Bearer"})


def get_claims(
    token: Annotated[str | None, Depends(bearer)],
) -> dict[str, Any]:
    if token is None:
        raise unauthorized()
    try:
        return decode_access_token(token)
    except PyJWKClientConnectionError:
        raise HTTPException(503, "Login service unavailable") from None
    except PyJWTError:
        raise unauthorized() from None


def get_current_user(
    claims: Annotated[dict[str, Any], Depends(get_claims)], db: DbSession
) -> User:
    email = claims.get("email")
    if not email:
        raise unauthorized()
    name = claims.get("name") or email
    by_sub = select(User).where(User.keycloak_sub == claims["sub"])

    user = db.scalar(by_sub)
    if user is None:
        user = User(keycloak_sub=claims["sub"], email=email, name=name)
        db.add(user)
    else:
        user.email, user.name = email, name

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        user = db.scalar(by_sub)
        if user is None:
            raise HTTPException(409, "Email already in use") from None
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]

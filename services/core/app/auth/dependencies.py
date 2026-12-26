from typing import Annotated, Any

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKClientConnectionError, PyJWTError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.auth.tokens import decode_access_token
from app.db import DbSession
from app.models import User

bearer = HTTPBearer(auto_error=False)


def unauthorized() -> HTTPException:
    return HTTPException(401, "Not authenticated", {"WWW-Authenticate": "Bearer"})


def get_claims(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> dict[str, Any]:
    if credentials is None:
        raise unauthorized()
    try:
        return decode_access_token(credentials.credentials)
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

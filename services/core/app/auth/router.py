from fastapi import APIRouter

from app.auth.dependencies import CurrentUser
from app.auth.schemas import UserOut
from app.models import User

router = APIRouter(tags=["auth"])


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser) -> User:
    return user

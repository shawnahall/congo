import uuid

from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.addresses.schemas import AddressIn, AddressOut
from app.auth.dependencies import CurrentUser
from app.db import DbSession
from app.models import Address

router = APIRouter(prefix="/addresses", tags=["addresses"])


def get_owned(db: Session, user_id: uuid.UUID, address_id: uuid.UUID) -> Address:
    address = db.scalar(
        select(Address).where(Address.id == address_id, Address.user_id == user_id)
    )
    if address is None:
        raise HTTPException(404, "Address not found")
    return address


@router.get("", response_model=list[AddressOut])
def list_addresses(user: CurrentUser, db: DbSession):
    query = (
        select(Address)
        .where(Address.user_id == user.id)
        .order_by(Address.created_at, Address.id)
    )
    return db.scalars(query).all()


@router.post("", response_model=AddressOut, status_code=201)
def create_address(body: AddressIn, user: CurrentUser, db: DbSession):
    address = Address(user_id=user.id, **body.model_dump())
    db.add(address)
    db.commit()
    return address


@router.put("/{address_id}", response_model=AddressOut)
def update_address(
    address_id: uuid.UUID, body: AddressIn, user: CurrentUser, db: DbSession
):
    address = get_owned(db, user.id, address_id)
    for field, value in body.model_dump().items():
        setattr(address, field, value)
    db.commit()
    return address


@router.delete("/{address_id}", status_code=204)
def delete_address(address_id: uuid.UUID, user: CurrentUser, db: DbSession) -> None:
    db.delete(get_owned(db, user.id, address_id))
    db.commit()

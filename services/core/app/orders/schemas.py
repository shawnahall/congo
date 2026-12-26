import uuid
from datetime import datetime

from pydantic import BaseModel, Field, SecretStr

from app.addresses.schemas import AddressIn


class CheckoutIn(BaseModel):
    address_id: uuid.UUID
    card_number: SecretStr
    expected_total_cents: int = Field(ge=0)


class OrderItemOut(BaseModel):
    product_id: uuid.UUID
    name: str
    quantity: int
    unit_price_cents: int


class OrderOut(BaseModel):
    id: uuid.UUID
    status: str
    total_cents: int
    created_at: datetime
    shipping_address: AddressIn
    items: list[OrderItemOut]

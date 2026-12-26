import uuid

from pydantic import BaseModel, Field


class CartItemIn(BaseModel):
    quantity: int = Field(ge=1)


class CartItemOut(BaseModel):
    product_id: uuid.UUID
    name: str
    unit_price_cents: int
    quantity: int
    line_total_cents: int
    available: bool


class CartOut(BaseModel):
    items: list[CartItemOut]
    total_cents: int

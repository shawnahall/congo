import uuid

from pydantic import BaseModel


class ProductOut(BaseModel):
    id: uuid.UUID
    name: str
    description: str
    price_cents: int
    image_url: str | None
    stock: int

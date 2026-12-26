import uuid
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import select

from app.catalog.schemas import ProductOut
from app.db import DbSession
from app.models import Inventory, Product

router = APIRouter(prefix="/products", tags=["catalog"])

query = select(Product, Inventory.quantity - Inventory.reserved).join(
    Inventory, Inventory.product_id == Product.id
)


def to_out(product: Product, stock: int) -> ProductOut:
    return ProductOut(
        id=product.id,
        name=product.name,
        description=product.description,
        price_cents=product.price_cents,
        image_url=product.image_url,
        stock=stock,
    )


@router.get("")
def list_products(
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[ProductOut]:
    rows = db.execute(
        query.order_by(Product.name, Product.id).limit(limit).offset(offset)
    )
    return [to_out(product, stock) for product, stock in rows]


@router.get("/{product_id}")
def get_product(product_id: uuid.UUID, db: DbSession) -> ProductOut:
    row = db.execute(query.where(Product.id == product_id)).first()
    if row is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return to_out(*row)

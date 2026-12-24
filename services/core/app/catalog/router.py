import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.catalog.schemas import ProductOut
from app.db import get_db
from app.models import Inventory, Product

router = APIRouter(prefix="/products", tags=["catalog"])

query = select(Product, Inventory.quantity).join(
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
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> list[ProductOut]:
    rows = db.execute(
        query.order_by(Product.name, Product.id).limit(limit).offset(offset)
    )
    return [to_out(product, stock) for product, stock in rows]


@router.get("/{product_id}")
def get_product(product_id: uuid.UUID, db: Session = Depends(get_db)) -> ProductOut:
    row = db.execute(query.where(Product.id == product_id)).first()
    if row is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return to_out(*row)

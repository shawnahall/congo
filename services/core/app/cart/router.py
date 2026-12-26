import uuid

from fastapi import APIRouter, HTTPException
from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.auth.dependencies import CurrentUser
from app.cart.schemas import CartItemIn, CartItemOut, CartOut
from app.db import DbSession
from app.models import Cart, CartItem, Inventory, Product

router = APIRouter(prefix="/cart", tags=["cart"])


def build_cart(db: Session, user_id: uuid.UUID) -> CartOut:
    rows = db.execute(
        select(
            CartItem.quantity,
            Product,
            (Inventory.quantity - Inventory.reserved).label("stock"),
        )
        .join(Cart, Cart.id == CartItem.cart_id)
        .join(Product, Product.id == CartItem.product_id)
        .join(Inventory, Inventory.product_id == Product.id)
        .where(Cart.user_id == user_id)
        .order_by(Product.name, Product.id)
    )
    items = [
        CartItemOut(
            product_id=product.id,
            name=product.name,
            unit_price_cents=product.price_cents,
            quantity=quantity,
            line_total_cents=product.price_cents * quantity,
            available=quantity <= stock,
        )
        for quantity, product, stock in rows
    ]
    return CartOut(items=items, total_cents=sum(i.line_total_cents for i in items))


@router.get("")
def get_cart(user: CurrentUser, db: DbSession) -> CartOut:
    return build_cart(db, user.id)


@router.put("/items/{product_id}")
def set_item(
    product_id: uuid.UUID, body: CartItemIn, user: CurrentUser, db: DbSession
) -> CartOut:
    stock = db.scalar(
        select(Inventory.quantity - Inventory.reserved).where(
            Inventory.product_id == product_id
        )
    )
    if stock is None:
        raise HTTPException(404, "Product not found")
    if body.quantity > stock:
        raise HTTPException(409, f"Only {stock} available")

    db.execute(
        insert(Cart)
        .values(user_id=user.id)
        .on_conflict_do_nothing(index_elements=[Cart.user_id])
    )
    cart_id = db.scalar(select(Cart.id).where(Cart.user_id == user.id))
    statement = insert(CartItem).values(
        cart_id=cart_id, product_id=product_id, quantity=body.quantity
    )
    db.execute(
        statement.on_conflict_do_update(
            index_elements=[CartItem.cart_id, CartItem.product_id],
            set_={"quantity": body.quantity, "modified_at": func.now()},
        )
    )
    db.commit()
    return build_cart(db, user.id)


@router.delete("/items/{product_id}")
def remove_item(product_id: uuid.UUID, user: CurrentUser, db: DbSession) -> CartOut:
    cart_id = select(Cart.id).where(Cart.user_id == user.id).scalar_subquery()
    db.execute(
        delete(CartItem).where(
            CartItem.cart_id == cart_id, CartItem.product_id == product_id
        )
    )
    db.commit()
    return build_cart(db, user.id)

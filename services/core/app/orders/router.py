import uuid
from typing import Annotated

from fastapi import APIRouter, Header, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.addresses.schemas import AddressIn
from app.auth.dependencies import CurrentUser
from app.db import DbSession
from app.models import Order, OrderItem, Product
from app.orders.checkout import place_order
from app.orders.schemas import CheckoutIn, OrderItemOut, OrderOut
from app.orders.service import cancel_order

router = APIRouter(tags=["orders"])


def to_out(db: Session, order: Order) -> OrderOut:
    rows = db.execute(
        select(OrderItem, Product.name)
        .join(Product, Product.id == OrderItem.product_id)
        .where(OrderItem.order_id == order.id)
        .order_by(Product.name)
    )
    return OrderOut(
        id=order.id,
        status=order.status,
        total_cents=order.total_cents,
        created_at=order.created_at,
        shipping_address=AddressIn.model_validate(order, from_attributes=True),
        items=[
            OrderItemOut(
                product_id=item.product_id,
                name=name,
                quantity=item.quantity,
                unit_price_cents=item.unit_price_cents,
            )
            for item, name in rows
        ],
    )


def get_owned_order(db: Session, user_id: uuid.UUID, order_id: uuid.UUID) -> Order:
    order = db.scalar(
        select(Order).where(Order.id == order_id, Order.user_id == user_id)
    )
    if order is None:
        raise HTTPException(404, "Order not found")
    return order


@router.post("/checkout", status_code=201)
def checkout(
    body: CheckoutIn,
    idempotency_key: Annotated[uuid.UUID, Header()],
    user: CurrentUser,
    db: DbSession,
) -> OrderOut:
    return to_out(db, place_order(db, user.id, idempotency_key, body))


@router.get("/orders")
def list_orders(
    user: CurrentUser,
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[OrderOut]:
    orders = db.scalars(
        select(Order)
        .where(Order.user_id == user.id)
        .order_by(Order.created_at.desc(), Order.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return [to_out(db, order) for order in orders]


@router.get("/orders/{order_id}")
def get_order(order_id: uuid.UUID, user: CurrentUser, db: DbSession) -> OrderOut:
    return to_out(db, get_owned_order(db, user.id, order_id))


@router.post("/orders/{order_id}/cancel")
def cancel(order_id: uuid.UUID, user: CurrentUser, db: DbSession) -> OrderOut:
    order = get_owned_order(db, user.id, order_id)
    try:
        cancel_order(db, order)
    except ValueError as error:
        raise HTTPException(409, str(error)) from None
    return to_out(db, order)

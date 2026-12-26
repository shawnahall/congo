import uuid

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import Inventory, Order, OrderItem, Payment


def release_reservation(db: Session, order_id: uuid.UUID, shipped: bool) -> None:
    items = db.scalars(
        select(OrderItem)
        .where(OrderItem.order_id == order_id)
        .order_by(OrderItem.product_id)
    )
    for item in items:
        changes = {"reserved": Inventory.reserved - item.quantity}
        if shipped:
            changes["quantity"] = Inventory.quantity - item.quantity
        db.execute(
            update(Inventory)
            .where(Inventory.product_id == item.product_id)
            .values(changes)
        )


def cancel_order(db: Session, order: Order) -> None:
    db.refresh(order, with_for_update=True)
    if order.status == "cancelled":
        return
    if order.status != "paid":
        raise ValueError("Only paid, unshipped orders can be canceled")
    release_reservation(db, order.id, shipped=False)
    db.execute(
        update(Payment)
        .where(Payment.order_id == order.id, Payment.status == "approved")
        .values(status="refunded")
    )
    order.status = "cancelled"
    db.commit()


def ship_order(db: Session, order_id: uuid.UUID) -> None:
    order = db.get(Order, order_id, with_for_update=True, populate_existing=True)
    if order is None or order.status != "paid":
        raise ValueError("Order not found or not ready to ship")
    release_reservation(db, order.id, shipped=True)
    order.status = "shipped"
    db.commit()

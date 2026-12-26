import hashlib
import uuid

from fastapi import HTTPException
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.addresses.router import get_owned
from app.models import Cart, CartItem, Inventory, Order, OrderItem, Payment, Product
from app.orders.schemas import CheckoutIn

TEST_CARDS = {"4242424242424242": True, "4000000000000002": False}
ADDRESS_FIELDS = (
    "full_name", "line1", "line2", "city", "state", "postal_code", "country_code",
)


def place_order(
    db: Session, user_id: uuid.UUID, key: uuid.UUID, body: CheckoutIn
) -> Order:
    fingerprint = f"{body.address_id}:{body.expected_total_cents}"
    request_hash = hashlib.sha256(fingerprint.encode()).hexdigest()

    # Lock the cart so one shopper's checkouts run one at a time
    cart = db.scalar(select(Cart).where(Cart.user_id == user_id).with_for_update())

    existing = db.scalar(
        select(Order).where(Order.user_id == user_id, Order.idempotency_key == key)
    )
    if existing:
        if existing.request_hash != request_hash:
            raise HTTPException(422, "Idempotency key used for a different request")
        return existing

    card = body.card_number.get_secret_value()
    if card not in TEST_CARDS:
        raise HTTPException(422, "Use a test card number")
    approved = TEST_CARDS[card]
    address = get_owned(db, user_id, body.address_id)

    rows = []
    if cart:
        rows = db.execute(
            select(CartItem, Product)
            .join(Product, Product.id == CartItem.product_id)
            .where(CartItem.cart_id == cart.id)
            .order_by(CartItem.product_id)
            .with_for_update(of=CartItem)
        ).all()
    if not rows:
        raise HTTPException(400, "Cart is empty")

    total = sum(product.price_cents * item.quantity for item, product in rows)
    if total != body.expected_total_cents:
        raise HTTPException(409, "Prices changed. Review your cart")

    if approved:
        for item, product in rows:
            result = db.execute(
                update(Inventory)
                .where(
                    Inventory.product_id == product.id,
                    Inventory.quantity - Inventory.reserved >= item.quantity,
                )
                .values(reserved=Inventory.reserved + item.quantity)
            )
            if result.rowcount == 0:
                db.rollback()
                raise HTTPException(409, "Not enough stock")

    order = Order(
        user_id=user_id,
        status="paid" if approved else "payment_failed",
        total_cents=total,
        idempotency_key=key,
        request_hash=request_hash,
        **{field: getattr(address, field) for field in ADDRESS_FIELDS},
    )
    db.add(order)
    db.flush()  # sends the INSERT so order.id exists, without committing
    for item, product in rows:
        db.add(
            OrderItem(
                order_id=order.id,
                product_id=product.id,
                quantity=item.quantity,
                unit_price_cents=product.price_cents,
            )
        )
    db.add(
        Payment(
            order_id=order.id,
            status="approved" if approved else "declined",
            card_last4=card[-4:],
        )
    )
    if approved:
        item_ids = [item.id for item, _ in rows]
        db.execute(delete(CartItem).where(CartItem.id.in_(item_ids)))
    db.commit()
    return order

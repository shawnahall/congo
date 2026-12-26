import uuid
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.auth.dependencies import get_claims
from app.config import settings
from app.db import engine
from app.main import app
from app.models import Address, Base, Cart, CartItem, Inventory, Product, User
from app.orders.checkout import place_order
from app.orders.schemas import CheckoutIn
from app.orders.service import ship_order

GOOD_CARD = "4242424242424242"
BAD_CARD = "4000000000000002"
ADDRESS = {
    "full_name": "Test Shopper",
    "line1": "1 Main St",
    "city": "Springfield",
    "state": "UT",
    "postal_code": "84000",
    "country_code": "US",
}


def as_shopper(sub):
    claims = {"sub": sub, "email": f"{sub}@example.com", "name": sub}
    app.dependency_overrides[get_claims] = lambda: claims


@pytest.fixture
def shop(client, db):
    product = Product(name="Widget", description="A widget", price_cents=250)
    db.add(product)
    db.flush()
    db.add(Inventory(product_id=product.id, quantity=3))
    db.commit()
    product_id = product.id
    as_shopper("a")
    client.put(f"/cart/items/{product_id}", json={"quantity": 2})
    address = client.post("/addresses", json=ADDRESS).json()
    body = {
        "address_id": address["id"],
        "card_number": GOOD_CARD,
        "expected_total_cents": 500,
    }
    return product_id, body


def checkout(client, body, key=None):
    headers = {"Idempotency-Key": str(key or uuid.uuid4())}
    return client.post("/checkout", json=body, headers=headers)


def stock(db, product_id):
    query = select(Inventory.quantity, Inventory.reserved).where(
        Inventory.product_id == product_id
    )
    return tuple(db.execute(query).one())


def test_approved_order_reserves_stock(client, db, shop):
    product_id, body = shop
    order = checkout(client, body).json()
    assert (order["status"], order["total_cents"]) == ("paid", 500)
    assert stock(db, product_id) == (3, 2)
    assert client.get("/cart").json()["items"] == []


def test_retry_returns_same_order(client, db, shop):
    product_id, body = shop
    key = uuid.uuid4()
    first = checkout(client, body, key).json()
    second = checkout(client, body, key).json()
    assert first["id"] == second["id"]
    assert stock(db, product_id) == (3, 2)
    changed = body | {"expected_total_cents": 1}
    assert checkout(client, changed, key).status_code == 422


def test_declined_payment_keeps_cart(client, db, shop):
    product_id, body = shop
    order = checkout(client, body | {"card_number": BAD_CARD}).json()
    assert order["status"] == "payment_failed"
    assert stock(db, product_id) == (3, 0)
    assert client.get("/cart").json()["items"]


@pytest.mark.parametrize(
    "change, status",
    [({"expected_total_cents": 499}, 409), ({"card_number": "1234"}, 422)],
)
def test_rejected_checkout(client, db, shop, change, status):
    product_id, body = shop
    assert checkout(client, body | change).status_code == status
    assert stock(db, product_id) == (3, 0)


def test_cancel_releases_once(client, db, shop):
    product_id, body = shop
    url = f"/orders/{checkout(client, body).json()['id']}/cancel"
    assert client.post(url).json()["status"] == "cancelled"
    assert client.post(url).status_code == 200
    assert stock(db, product_id) == (3, 0)


def test_shipping_deducts_stock(client, db, shop):
    product_id, body = shop
    order_id = checkout(client, body).json()["id"]
    ship_order(db, uuid.UUID(order_id))
    assert stock(db, product_id) == (1, 0)
    assert client.post(f"/orders/{order_id}/cancel").status_code == 409


def test_orders_are_private(client, shop):
    _, body = shop
    url = f"/orders/{checkout(client, body).json()['id']}"
    as_shopper("b")
    assert client.get("/orders").json() == []
    assert client.get(url).status_code == 404
    assert client.post(f"{url}/cancel").status_code == 404


def test_only_one_shopper_gets_last_unit():
    # Real commits on separate connections, so the two can actually compete
    race_engine = create_engine(
        engine.url.set(database=f"{settings.postgres_db}_test")
    )
    try:
        with Session(race_engine) as db:
            product = Product(name="Last", description="One left", price_cents=250)
            db.add(product)
            db.flush()
            db.add(Inventory(product_id=product.id, quantity=1))
            shoppers = []
            for name in ("x", "y"):
                user = User(
                    keycloak_sub=name, email=f"{name}@example.com", name=name
                )
                db.add(user)
                db.flush()
                address = Address(user_id=user.id, **ADDRESS)
                cart = Cart(user_id=user.id)
                db.add_all([address, cart])
                db.flush()
                db.add(CartItem(cart_id=cart.id, product_id=product.id, quantity=1))
                shoppers.append((user.id, address.id))
            db.commit()

        barrier = Barrier(2)

        def buy(shopper):
            user_id, address_id = shopper
            body = CheckoutIn(
                address_id=address_id,
                card_number=GOOD_CARD,
                expected_total_cents=250,
            )
            with Session(race_engine) as db:
                barrier.wait()
                try:
                    place_order(db, user_id, uuid.uuid4(), body)
                    return 201
                except HTTPException as error:
                    return error.status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            assert sorted(pool.map(buy, shoppers)) == [201, 409]
    finally:
        with race_engine.begin() as connection:
            for table in reversed(Base.metadata.sorted_tables):
                connection.execute(table.delete())
        race_engine.dispose()

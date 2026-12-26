import uuid

import pytest

from app.auth.dependencies import get_claims
from app.main import app
from app.models import Inventory, Product


def as_shopper(sub):
    claims = {"sub": sub, "email": f"{sub}@example.com", "name": sub}
    app.dependency_overrides[get_claims] = lambda: claims


@pytest.fixture
def url(db):
    product = Product(name="Widget", description="A widget", price_cents=250)
    db.add(product)
    db.flush()
    db.add(Inventory(product_id=product.id, quantity=3))
    db.commit()
    return f"/cart/items/{product.id}"


def test_set_is_safe_to_retry(client, url):
    as_shopper("a")
    client.put(url, json={"quantity": 2})
    cart = client.put(url, json={"quantity": 2}).json()
    assert cart["items"][0]["quantity"] == 2
    assert cart["total_cents"] == 500


@pytest.mark.parametrize("quantity, status", [(0, 422), (4, 409)])
def test_rejects_bad_quantity(client, url, quantity, status):
    as_shopper("a")
    assert client.put(url, json={"quantity": quantity}).status_code == status


def test_unknown_product(client):
    as_shopper("a")
    response = client.put(f"/cart/items/{uuid.uuid4()}", json={"quantity": 1})
    assert response.status_code == 404


def test_carts_are_separate(client, url):
    as_shopper("a")
    client.put(url, json={"quantity": 1})
    as_shopper("b")
    assert client.get("/cart").json()["items"] == []
    client.delete(url)
    as_shopper("a")
    assert len(client.get("/cart").json()["items"]) == 1


def test_remove_item(client, url):
    as_shopper("a")
    client.put(url, json={"quantity": 1})
    assert client.delete(url).json() == {"items": [], "total_cents": 0}


def test_cart_requires_login(client):
    assert client.get("/cart").status_code == 401

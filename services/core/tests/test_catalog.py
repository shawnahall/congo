import uuid

import pytest

from app.models import Inventory, Product


@pytest.fixture
def product(db):
    item = Product(name="Test Lamp", description="A lamp.", price_cents=1000)
    db.add(item)
    db.flush()
    db.add(Inventory(product_id=item.id, quantity=3))
    db.commit()
    return item


def test_list_products(client, product):
    response = client.get("/products")
    assert response.status_code == 200
    assert [p["name"] for p in response.json()] == ["Test Lamp"]


def test_get_product(client, product):
    response = client.get(f"/products/{product.id}")
    assert response.status_code == 200
    assert response.json()["stock"] == 3


def test_missing_product(client):
    assert client.get(f"/products/{uuid.uuid7()}").status_code == 404


def test_limit_too_large(client):
    assert client.get("/products?limit=500").status_code == 422

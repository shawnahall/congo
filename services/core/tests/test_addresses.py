import pytest

from app.auth.dependencies import get_claims
from app.main import app

ADDRESS = {
    "full_name": "Test Shopper",
    "line1": "1 Main St",
    "city": "Springfield",
    "state": "UT",
    "postal_code": "84000",
    "country_code": "us",
}


def as_shopper(sub):
    claims = {"sub": sub, "email": f"{sub}@example.com", "name": sub}
    app.dependency_overrides[get_claims] = lambda: claims


def create(client):
    response = client.post("/addresses", json=ADDRESS)
    assert response.status_code == 201
    return response.json()


def test_create_and_list(client):
    as_shopper("a")
    created = create(client)
    assert created["country_code"] == "US"
    assert client.get("/addresses").json() == [created]


def test_update_and_delete(client):
    as_shopper("a")
    url = f"/addresses/{create(client)['id']}"
    updated = client.put(url, json=ADDRESS | {"city": "Provo"})
    assert updated.json()["city"] == "Provo"
    assert client.delete(url).status_code == 204
    assert client.get("/addresses").json() == []


def test_other_shopper_has_no_access(client):
    as_shopper("a")
    url = f"/addresses/{create(client)['id']}"
    as_shopper("b")
    assert client.get("/addresses").json() == []
    assert client.put(url, json=ADDRESS).status_code == 404
    assert client.delete(url).status_code == 404


@pytest.mark.parametrize("change", [{"country_code": "USA"}, {"city": "   "}])
def test_rejects_invalid_address(client, change):
    as_shopper("a")
    assert client.post("/addresses", json=ADDRESS | change).status_code == 422


def test_addresses_require_login(client):
    assert client.get("/addresses").status_code == 401

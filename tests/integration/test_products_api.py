import pytest

pytestmark = pytest.mark.integration

URL = "/api/v1/products"
NEW = {"name": "Test keyboard", "price": 120000, "stock": 5, "category_id": 1}


def test_listing_is_paginated(client, juan):
    body = client.get(URL, headers=juan).json()
    assert body["total"] == 10 and body["total_pages"] == 2 and len(body["results"]) == 5
    assert len(client.get(f"{URL}?page=2", headers=juan).json()["results"]) == 5


def test_listing_filters_by_category(client, juan):
    assert client.get(f"{URL}?category_id=1", headers=juan).json()["total"] == 4
    assert client.get(f"{URL}?category_id=999", headers=juan).json()["total"] == 0


@pytest.mark.parametrize("query", ["per_page=51", "per_page=0", "page=0", "category_id=1%20OR%201=1"])
def test_listing_rejects_invalid_parameters(client, juan, query):
    assert client.get(f"{URL}?{query}", headers=juan).status_code == 422


def test_get_one_product_and_404(client, juan):
    assert client.get(f"{URL}/1", headers=juan).json()["name"] == 'Laptop 14"'
    assert client.get(f"{URL}/999", headers=juan).status_code == 404


def test_categories_are_listed_for_authenticated_users(client, juan):
    assert len(client.get("/api/v1/categories", headers=juan).json()) == 4
    assert client.get("/api/v1/categories").status_code == 401


def test_customers_cannot_write(client, juan):
    assert client.post(URL, json=NEW, headers=juan).status_code == 403
    assert client.patch(f"{URL}/1", json={"stock": 1}, headers=juan).status_code == 403
    assert client.delete(f"{URL}/1", headers=juan).status_code == 403


def test_admin_creates_a_product(client, admin):
    response = client.post(URL, json=NEW, headers=admin)
    assert response.status_code == 201
    assert response.json()["name"] == "Test keyboard"
    assert client.get(f"{URL}/{response.json()['id']}", headers=admin).status_code == 200


def test_create_validation_and_unknown_category(client, admin):
    assert client.post(URL, json={**NEW, "price": -5}, headers=admin).status_code == 422
    assert client.post(URL, json={**NEW, "category_id": 99}, headers=admin).status_code == 400


def test_patch_changes_only_the_fields_sent(client, admin):
    response = client.patch(f"{URL}/1", json={"stock": 77}, headers=admin)
    assert response.status_code == 200
    assert response.json()["stock"] == 77 and response.json()["name"] == 'Laptop 14"'


def test_patch_error_cases(client, admin):
    assert client.patch(f"{URL}/1", json={}, headers=admin).status_code == 400
    assert client.patch(f"{URL}/1", json={"name": None}, headers=admin).status_code == 400
    assert client.patch(f"{URL}/999", json={"stock": 1}, headers=admin).status_code == 404
    assert client.patch(f"{URL}/1", json={"category_id": 99}, headers=admin).status_code == 400
    assert client.patch(f"{URL}/1", json={"price": -1}, headers=admin).status_code == 422


def test_put_is_not_supported(client, admin):
    assert client.put(f"{URL}/1", json=NEW, headers=admin).status_code == 405


def test_delete_flow(client, admin):
    created = client.post(URL, json=NEW, headers=admin).json()["id"]
    assert client.delete(f"{URL}/{created}", headers=admin).status_code == 204
    assert client.delete(f"{URL}/{created}", headers=admin).status_code == 404


def test_deleting_a_product_used_by_orders_is_a_conflict(client, admin):
    assert client.delete(f"{URL}/1", headers=admin).status_code == 409

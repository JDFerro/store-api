import pytest

pytestmark = pytest.mark.integration


def test_customer_lists_only_their_own_orders(client, juan):
    orders = client.get("/api/v1/orders", headers=juan).json()
    assert [o["id"] for o in orders] == [1, 2]
    assert all(o["customer_id"] == 1 for o in orders)
    assert orders[0]["total"] == 3380000.0 and len(orders[0]["items"]) == 2


def test_admin_lists_every_order(client, admin):
    assert len(client.get("/api/v1/orders", headers=admin).json()) == 6


def test_customer_cannot_read_someone_elses_order_idor(client, juan):
    assert client.get("/api/v1/orders/1", headers=juan).status_code == 200
    assert client.get("/api/v1/orders/3", headers=juan).status_code == 404  # María's order
    assert client.get("/api/v1/orders/999", headers=juan).status_code == 404


def test_admin_can_read_any_order(client, admin):
    assert client.get("/api/v1/orders/3", headers=admin).status_code == 200


def test_new_customer_without_customer_record_sees_no_orders(client):
    client.post("/api/v1/auth/register", json={"username": "fresh_user", "password": "Password123"})
    token = client.post(
        "/api/v1/auth/login", data={"username": "fresh_user", "password": "Password123"}
    ).json()["access_token"]
    assert client.get("/api/v1/orders", headers={"Authorization": f"Bearer {token}"}).json() == []


def test_user_administration_is_admin_only_and_hides_hashes(client, juan, admin):
    assert client.get("/api/v1/admin/users", headers=juan).status_code == 403
    users = client.get("/api/v1/admin/users", headers=admin).json()
    assert {u["username"] for u in users} == {"admin", "juan", "maria"}
    assert all("password_hash" not in u for u in users)

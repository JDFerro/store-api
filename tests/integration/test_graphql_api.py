from datetime import UTC

import pytest

pytestmark = pytest.mark.integration


def run(client, query, headers=None, variables=None):
    return client.post(
        "/graphql", json={"query": query, "variables": variables or {}}, headers=headers or {}
    ).json()


def test_queries_require_authentication(client):
    assert "errors" in run(client, "{ products { name } }")


def test_authenticated_customer_can_query(client, juan):
    data = run(client, "{ products { name price category { name } } }", juan)["data"]["products"]
    assert len(data) == 10 and data[0]["category"]["name"] == "Electrónica"


def test_filter_by_category_and_nested_products(client, juan):
    assert len(run(client, "{ products(categoryId: 2) { name } }", juan)["data"]["products"]) == 2
    categories = run(client, "{ categories { name products { name } } }", juan)["data"]["categories"]
    assert len(categories) == 4 and len(categories[0]["products"]) == 4


def test_single_product_and_missing_product(client, juan):
    assert run(client, "{ product(id: 3) { name } }", juan)["data"]["product"]["name"] == "Mouse inalámbrico"
    assert run(client, "{ product(id: 999) { name } }", juan)["data"]["product"] is None


def test_query_with_variables(client, juan):
    query = "query ($id: Int!) { product(id: $id) { id } }"
    assert run(client, query, juan, {"id": 2})["data"]["product"]["id"] == 2


def test_mutations_are_admin_only(client, juan, admin):
    mutation = 'mutation { createProduct(name: "GQL", price: 10, stock: 1, categoryId: 2) { id } }'
    denied = run(client, mutation, juan)
    assert "errors" in denied and denied["data"] is None
    created = run(client, mutation, admin)["data"]["createProduct"]["id"]
    assert client.get(f"/api/v1/products/{created}", headers=admin).status_code == 200  # shared database


def test_create_product_business_rules(client, admin):
    unknown = 'mutation { createProduct(name: "x", price: 1, stock: 1, categoryId: 99) { id } }'
    negative = 'mutation { createProduct(name: "x", price: -5, stock: 1, categoryId: 1) { id } }'
    assert "does not exist" in run(client, unknown, admin)["errors"][0]["message"]
    assert "price" in run(client, negative, admin)["errors"][0]["message"]


def test_update_stock(client, admin):
    result = run(client, "mutation { updateStock(id: 1, newStock: 99) { stock } }", admin)
    assert result["data"]["updateStock"]["stock"] == 99
    assert (
        run(client, "mutation { updateStock(id: 999, newStock: 1) { id } }", admin)["data"]["updateStock"]
        is None
    )


def test_forged_token_is_refused(client):
    from datetime import datetime, timedelta

    import jwt

    forged = jwt.encode(
        {"sub": "admin", "exp": datetime.now(UTC) + timedelta(hours=1)},
        "another-key-with-more-than-32-bytes-for-test!",
        algorithm="HS256",
    )
    assert "errors" in run(client, "{ products { name } }", {"Authorization": f"Bearer {forged}"})

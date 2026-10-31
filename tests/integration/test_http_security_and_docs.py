import pytest

pytestmark = pytest.mark.integration


def test_security_headers_are_present(client, juan):
    headers = client.get("/api/v1/products", headers=juan).headers
    assert headers["x-content-type-options"] == "nosniff"
    assert headers["x-frame-options"] == "DENY"
    assert headers["referrer-policy"] == "no-referrer"
    assert headers["cache-control"] == "no-store"


def test_cors_only_allows_listed_origins(client, juan):
    evil = client.get("/api/v1/products", headers={**juan, "Origin": "https://evil.example"})
    good = client.get("/api/v1/products", headers={**juan, "Origin": "http://localhost:3000"})
    assert "access-control-allow-origin" not in evil.headers
    assert good.headers["access-control-allow-origin"] == "http://localhost:3000"


def test_swagger_ui_and_document_are_served(client):
    assert client.get("/docs").status_code == 200
    document = client.get("/swagger.json").json()
    product_operations = document["paths"]["/api/v1/products/{product_id}"]
    assert "patch" in product_operations and "put" not in product_operations
    assert "OAuth2PasswordBearer" in document["components"]["securitySchemes"]

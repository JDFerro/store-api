import pytest
from fastapi.testclient import TestClient

from app import cli
from app.config import Settings
from app.main import create_app


@pytest.fixture(autouse=True)
def fresh_database(settings: Settings, test_database: None) -> None:
    """Every test starts from the same schema + sample data + demo users."""
    cli.run_sql_files(settings, cli.SCHEMA_FILES)
    cli.seed_demo_users(settings)


@pytest.fixture
def client(settings: Settings):
    # Entering the context runs the lifespan: builds the container and the DB pool.
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def _login(client: TestClient, username: str, password: str) -> dict[str, str]:
    response = client.post("/api/v1/auth/login", data={"username": username, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def admin(client: TestClient) -> dict[str, str]:
    return _login(client, "admin", "Admin123!")


@pytest.fixture
def juan(client: TestClient) -> dict[str, str]:
    return _login(client, "juan", "Customer123!")


@pytest.fixture
def maria(client: TestClient) -> dict[str, str]:
    return _login(client, "maria", "Customer456!")

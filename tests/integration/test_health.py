import pytest

pytestmark = pytest.mark.integration


def test_liveness_needs_no_authentication(client):
    assert client.get("/health/live").json() == {"status": "ok"}


def test_readiness_reports_database_state(client):
    assert client.get("/health/ready").status_code == 200
    client.app.state.container.db.ping = lambda: False
    response = client.get("/health/ready")
    assert response.status_code == 503

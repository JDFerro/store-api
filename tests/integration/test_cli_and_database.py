import pytest

from app import cli

pytestmark = pytest.mark.integration


def test_init_auth_is_idempotent_and_keeps_existing_data(settings, client):
    cli.run_sql_files(settings, cli.AUTH_FILES)
    cli.run_sql_files(settings, cli.AUTH_FILES)
    with client.app.state.container.db.cursor() as cursor:
        cursor.execute("SELECT COUNT(*) AS n FROM products")
        assert cursor.fetchone()["n"] == 10


def test_demo_users_can_be_reseeded(settings):
    cli.seed_demo_users(settings)
    cli.seed_demo_users(settings)


def test_main_dispatches_commands(settings, monkeypatch):
    monkeypatch.setattr(cli, "get_settings", lambda: settings)
    assert cli.main(["init-auth"]) == 0
    assert cli.main(["seed-demo-users"]) == 0
    assert cli.main(["init-db", "--yes"]) == 0


def test_repository_rejects_unknown_columns(client):
    from app.repositories.products import ProductRepository

    repository = ProductRepository(client.app.state.container.db)
    with pytest.raises(ValueError, match="not updatable"):
        repository.update(1, {"id": 5})

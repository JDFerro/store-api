import pytest
from pydantic import SecretStr

from app import cli
from app.config import Settings


def production_settings():
    return Settings(
        _env_file=None,
        _secrets_dir=None,
        environment="production",
        db_password=SecretStr("x"),
        jwt_secret=SecretStr("y" * 40),
    )


def test_demo_users_are_refused_in_production():
    with pytest.raises(SystemExit, match="production"):
        cli.seed_demo_users(production_settings())


def test_init_db_requires_explicit_confirmation(monkeypatch, capsys):
    monkeypatch.setattr(cli, "get_settings", production_settings)
    assert cli.main(["init-db"]) == 1
    assert "--yes" in capsys.readouterr().out

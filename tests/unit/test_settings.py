import pytest
from pydantic import SecretStr, ValidationError

from app.config import Settings

LONG_SECRET = "a-long-enough-secret-for-the-unit-tests-0123456789"


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for name in ("DB_PASSWORD", "JWT_SECRET", "DB_HOST", "ENVIRONMENT"):
        monkeypatch.delenv(name, raising=False)


def build(**overrides):
    return Settings(_env_file=None, _secrets_dir=None, **overrides)


def test_secrets_are_required_and_have_no_default():
    with pytest.raises(ValidationError) as error:
        build()
    missing = {item["loc"][0] for item in error.value.errors()}
    assert {"db_password", "jwt_secret"} <= missing


def test_short_jwt_secret_is_rejected():
    with pytest.raises(ValidationError, match="at least 32"):
        build(db_password=SecretStr("pw"), jwt_secret=SecretStr("too-short"))


def test_secrets_never_appear_in_repr_or_str():
    settings = build(db_password=SecretStr("super-secret-db-pass"), jwt_secret=SecretStr(LONG_SECRET))
    text = repr(settings) + str(settings)
    assert "super-secret-db-pass" not in text
    assert LONG_SECRET not in text
    assert settings.db_password.get_secret_value() == "super-secret-db-pass"


def test_values_are_read_from_environment(monkeypatch):
    monkeypatch.setenv("DB_PASSWORD", "from-env")
    monkeypatch.setenv("JWT_SECRET", LONG_SECRET)
    monkeypatch.setenv("DB_HOST", "db.internal")
    settings = build()
    assert settings.db_password.get_secret_value() == "from-env"
    assert settings.db_host == "db.internal"


def test_values_are_read_from_a_secrets_directory(tmp_path):
    (tmp_path / "db_password").write_text("from-file")
    (tmp_path / "jwt_secret").write_text(LONG_SECRET)
    settings = Settings(_env_file=None, _secrets_dir=tmp_path)
    assert settings.db_password.get_secret_value() == "from-file"
    assert settings.jwt_secret.get_secret_value() == LONG_SECRET


def test_is_production_flag():
    base = {"db_password": SecretStr("x"), "jwt_secret": SecretStr(LONG_SECRET)}
    assert build(environment="production", **base).is_production
    assert not build(**base).is_production

"""Shared fixtures.

Integration tests run against a DEDICATED database named "<DB_NAME>_test", which
is dropped and recreated for every test session. Your development database is
never touched. Connection credentials come from the same environment / .env
file as the application (DB_HOST, DB_PORT, DB_USER, DB_PASSWORD).
"""

import psycopg2
import pytest
from pydantic import SecretStr

from app.config import Settings

TEST_JWT_SECRET = "test-only-secret-with-more-than-thirty-two-characters"


@pytest.fixture(scope="session")
def settings() -> Settings:
    base = Settings(jwt_secret=SecretStr(TEST_JWT_SECRET))
    return base.model_copy(
        update={
            "db_name": f"{base.db_name}_test",
            "environment": "test",
            "bcrypt_rounds": 4,  # fast hashing: strength is irrelevant in tests
        }
    )


@pytest.fixture(scope="session")
def test_database(settings: Settings) -> None:
    """(Re)create the empty test database once per session."""
    connection = psycopg2.connect(
        host=settings.db_host,
        port=settings.db_port,
        dbname="postgres",
        user=settings.db_user,
        password=settings.db_password.get_secret_value(),
    )
    connection.autocommit = True  # CREATE/DROP DATABASE cannot run in a transaction
    try:
        with connection.cursor() as cursor:
            cursor.execute(f'DROP DATABASE IF EXISTS "{settings.db_name}" WITH (FORCE)')
            cursor.execute(f'CREATE DATABASE "{settings.db_name}"')
    finally:
        connection.close()

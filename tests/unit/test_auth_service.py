from datetime import UTC, datetime, timedelta

import jwt
import pytest

from app.domain.errors import (
    BadRequestError,
    InvalidCredentialsError,
    TooManyAttemptsError,
    UsernameTakenError,
)
from app.security.passwords import PasswordHasher
from app.security.rate_limit import LoginRateLimiter
from app.security.tokens import TokenService
from app.services.auth import AuthService

from .fakes import FakeUserRepository

SECRET = "unit-test-secret-with-more-than-thirty-two-chars"


@pytest.fixture
def users():
    return FakeUserRepository()


@pytest.fixture
def service(users):
    return AuthService(
        users=users,
        hasher=PasswordHasher(rounds=4),
        tokens=TokenService(secret=SECRET, algorithm="HS256", expire_minutes=15),
        limiter=LoginRateLimiter(max_attempts=3, lock_seconds=60),
    )


def test_register_creates_a_customer_with_a_hashed_password(service, users):
    user = service.register("ana_99", "Password123")
    assert user.role == "customer"
    assert users.users["ana_99"].password_hash != "Password123"


def test_register_rejects_duplicates_and_passwords_over_72_bytes(service):
    service.register("ana_99", "Password123")
    with pytest.raises(UsernameTakenError):
        service.register("ana_99", "Password123")
    with pytest.raises(BadRequestError):
        service.register("bob_99", "ñ" * 40)  # 80 bytes


def test_login_returns_a_token_that_authenticates_the_user(service):
    service.register("ana_99", "Password123")
    token = service.login("ana_99", "Password123")
    assert service.authenticate_token(token).username == "ana_99"


def test_wrong_password_and_unknown_user_give_the_same_error(service):
    service.register("ana_99", "Password123")
    with pytest.raises(InvalidCredentialsError) as wrong_password:
        service.login("ana_99", "nope")
    with pytest.raises(InvalidCredentialsError) as unknown_user:
        service.login("ghost", "nope")
    assert wrong_password.value.message == unknown_user.value.message


def test_account_locks_even_for_the_correct_password(service):
    service.register("ana_99", "Password123")
    for _ in range(3):
        with pytest.raises(InvalidCredentialsError):
            service.login("ana_99", "nope")
    with pytest.raises(TooManyAttemptsError):
        service.login("ana_99", "Password123")


def test_token_of_a_deleted_user_is_not_accepted(service, users):
    service.register("ana_99", "Password123")
    token = service.login("ana_99", "Password123")
    users.users.clear()
    assert service.authenticate_token(token) is None


def test_invalid_tokens_authenticate_nobody(service):
    expired = jwt.encode(
        {"sub": "ana_99", "exp": datetime.now(UTC) - timedelta(minutes=1)}, SECRET, algorithm="HS256"
    )
    assert service.authenticate_token(expired) is None
    assert service.authenticate_token("garbage") is None


def test_token_lifetime_is_exposed(service):
    assert service.token_expire_minutes == 15

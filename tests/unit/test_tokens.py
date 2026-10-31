from datetime import UTC, datetime, timedelta

import jwt

from app.security.tokens import TokenService

SECRET = "unit-test-secret-with-more-than-thirty-two-chars"
NOW = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)


def service(now=NOW, secret=SECRET):
    return TokenService(secret=secret, algorithm="HS256", expire_minutes=15, now=lambda: now)


def test_round_trip_returns_the_subject():
    token = service(now=datetime.now(UTC)).create("juan", "customer")
    assert service(now=datetime.now(UTC)).decode_subject(token) == "juan"


def test_expired_token_is_rejected():
    long_ago = datetime.now(UTC) - timedelta(hours=1)
    token = service(now=long_ago).create("juan", "customer")
    assert service().decode_subject(token) is None


def test_token_signed_with_another_key_is_rejected():
    forged = service(now=datetime.now(UTC), secret="x" * 40).create("admin", "admin")
    assert service().decode_subject(forged) is None


def test_alg_none_token_is_rejected():
    unsigned = jwt.encode(
        {"sub": "admin", "exp": datetime.now(UTC) + timedelta(hours=1)}, key=None, algorithm="none"
    )
    assert service().decode_subject(unsigned) is None


def test_token_without_expiry_is_rejected():
    token = jwt.encode({"sub": "juan"}, SECRET, algorithm="HS256")
    assert service().decode_subject(token) is None


def test_non_string_subject_is_rejected():
    token = jwt.encode({"sub": 123, "exp": datetime.now(UTC) + timedelta(hours=1)}, SECRET, algorithm="HS256")
    assert service().decode_subject(token) is None


def test_garbage_is_rejected():
    assert service().decode_subject("not.a.jwt") is None

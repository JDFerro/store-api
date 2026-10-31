"""Authentication use cases: register, login and token validation."""

import logging

from app.domain.errors import BadRequestError, InvalidCredentialsError
from app.domain.models import User
from app.repositories.users import UserRepository
from app.security.passwords import BCRYPT_MAX_BYTES, PasswordHasher
from app.security.rate_limit import LoginRateLimiter
from app.security.tokens import TokenService

logger = logging.getLogger(__name__)


class AuthService:
    def __init__(
        self,
        users: UserRepository,
        hasher: PasswordHasher,
        tokens: TokenService,
        limiter: LoginRateLimiter,
    ) -> None:
        self._users = users
        self._hasher = hasher
        self._tokens = tokens
        self._limiter = limiter

    @property
    def token_expire_minutes(self) -> int:
        return self._tokens.expire_minutes

    def register(self, username: str, password: str) -> User:
        """Create a *customer* account. The role never comes from the caller."""
        if len(password.encode("utf-8")) > BCRYPT_MAX_BYTES:
            raise BadRequestError(f"Password too long (max {BCRYPT_MAX_BYTES} bytes)")
        return self._users.create(username=username, password_hash=self._hasher.hash(password))

    def login(self, username: str, password: str) -> str:
        """Return an access token or raise. Never says whether user or password failed."""
        self._limiter.check(username)

        user = self._users.get_by_username(username)
        # ALWAYS verify a hash, even for unknown users, to keep timing uniform.
        stored_hash = user.password_hash if user else self._hasher.dummy_hash
        valid = self._hasher.verify(password, stored_hash) and user is not None

        if not valid or user is None:
            self._limiter.record_failure(username)
            logger.warning("Failed login attempt for username=%r", username)
            raise InvalidCredentialsError()

        self._limiter.reset(username)
        return self._tokens.create(user.username, user.role)

    def authenticate_token(self, token: str) -> User | None:
        """Resolve a token to a user. Role and existence come from the database,
        so a role change or a deleted account applies immediately."""
        username = self._tokens.decode_subject(token)
        return self._users.get_by_username(username) if username else None

    def list_users(self) -> list[User]:
        return self._users.list_all()

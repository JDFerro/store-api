"""JWT creation and validation."""

from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import jwt


class TokenService:
    def __init__(
        self,
        *,
        secret: str,
        algorithm: str,
        expire_minutes: int,
        now: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._secret = secret
        self._algorithm = algorithm
        self._expire = timedelta(minutes=expire_minutes)
        self._now = now
        self.expire_minutes = expire_minutes

    def create(self, username: str, role: str) -> str:
        issued_at = self._now()
        payload = {
            "sub": username,
            "role": role,  # informative only: authorization re-reads the role from the database
            "iat": issued_at,
            "exp": issued_at + self._expire,
        }
        return jwt.encode(payload, self._secret, algorithm=self._algorithm)

    def decode_subject(self, token: str) -> str | None:
        """Return the username inside a valid token, or None if it is invalid/expired."""
        try:
            payload = jwt.decode(
                token,
                self._secret,
                # The algorithm is FIXED here: never trust the one the token claims
                # (blocks the classic "alg: none" attack).
                algorithms=[self._algorithm],
                options={"require": ["exp", "sub"]},
            )
        except jwt.PyJWTError:
            return None
        subject = payload.get("sub")
        return subject if isinstance(subject, str) else None

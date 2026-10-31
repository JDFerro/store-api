"""Password hashing with bcrypt (salted, deliberately slow)."""

import bcrypt

BCRYPT_MAX_BYTES = 72  # bcrypt ignores (or rejects) anything beyond this


class PasswordHasher:
    def __init__(self, rounds: int = 12) -> None:
        self._rounds = rounds
        # Verified when the username does not exist, so the response time is the
        # same as for a wrong password (prevents user enumeration by timing).
        self.dummy_hash = self.hash("padding-to-equalize-response-time")

    def hash(self, password: str) -> str:
        salt = bcrypt.gensalt(rounds=self._rounds)
        return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")

    @staticmethod
    def verify(password: str, password_hash: str) -> bool:
        try:
            return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
        except ValueError:  # malformed hash or password too long
            return False

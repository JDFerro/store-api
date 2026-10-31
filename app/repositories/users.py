"""Persistence for users (authentication accounts)."""

from psycopg2 import errors as pg_errors

from app.database import Database
from app.domain.errors import UsernameTakenError
from app.domain.models import ROLE_CUSTOMER, User

_GET_BY_USERNAME = "SELECT id, username, password_hash, role, customer_id FROM users WHERE username = %s"
_LIST = "SELECT id, username, password_hash, role, customer_id FROM users ORDER BY id"
_INSERT = (
    "INSERT INTO users (username, password_hash, role) VALUES (%s, %s, %s) "
    "RETURNING id, username, password_hash, role, customer_id"
)


class UserRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    def get_by_username(self, username: str) -> User | None:
        with self._db.cursor() as cur:
            cur.execute(_GET_BY_USERNAME, (username,))
            row = cur.fetchone()
        return User(**row) if row else None

    def list_all(self) -> list[User]:
        with self._db.cursor() as cur:
            cur.execute(_LIST)
            return [User(**row) for row in cur.fetchall()]

    def create(self, *, username: str, password_hash: str, role: str = ROLE_CUSTOMER) -> User:
        try:
            with self._db.cursor(commit=True) as cur:
                cur.execute(_INSERT, (username, password_hash, role))
                return User(**cur.fetchone())
        except pg_errors.UniqueViolation as exc:
            raise UsernameTakenError() from exc

    def upsert(self, *, username: str, password_hash: str, role: str, customer_id: int | None) -> None:
        with self._db.cursor(commit=True) as cur:
            cur.execute(
                "INSERT INTO users (username, password_hash, role, customer_id) "
                "VALUES (%s, %s, %s, %s) ON CONFLICT (username) DO UPDATE "
                "SET password_hash = EXCLUDED.password_hash, role = EXCLUDED.role, "
                "customer_id = EXCLUDED.customer_id",
                (username, password_hash, role, customer_id),
            )

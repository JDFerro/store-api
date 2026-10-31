"""Persistence for categories."""

from app.database import Database
from app.domain.models import Category

_LIST = "SELECT id, name, description FROM categories ORDER BY id"
_GET = "SELECT id, name, description FROM categories WHERE id = %s"


class CategoryRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    def list_all(self) -> list[Category]:
        with self._db.cursor() as cur:
            cur.execute(_LIST)
            return [Category(**row) for row in cur.fetchall()]

    def get(self, category_id: int) -> Category | None:
        with self._db.cursor() as cur:
            cur.execute(_GET, (category_id,))
            row = cur.fetchone()
        return Category(**row) if row else None

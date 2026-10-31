"""Persistence for products."""

from collections.abc import Mapping
from typing import Any

from psycopg2 import errors as pg_errors
from psycopg2 import sql

from app.database import Database
from app.domain.errors import ProductInUseError, UnknownCategoryError
from app.domain.models import Page, Product

_COLUMNS = "id, name, price::float AS price, stock, category_id"  # composed with sql.SQL in update()

# Complete, static statements: nothing is ever concatenated into SQL.
_COUNT = (
    "SELECT COUNT(*) AS n FROM products WHERE (%(category_id)s::int IS NULL OR category_id = %(category_id)s)"
)
_LIST_PAGE = (
    "SELECT id, name, price::float AS price, stock, category_id FROM products "
    "WHERE (%(category_id)s::int IS NULL OR category_id = %(category_id)s) "
    "ORDER BY id LIMIT %(limit)s OFFSET %(offset)s"
)
_LIST_ALL = (
    "SELECT id, name, price::float AS price, stock, category_id FROM products "
    "WHERE (%(category_id)s::int IS NULL OR category_id = %(category_id)s) ORDER BY id"
)
_GET = "SELECT id, name, price::float AS price, stock, category_id FROM products WHERE id = %s"
_INSERT = (
    "INSERT INTO products (name, price, stock, category_id) VALUES (%s, %s, %s, %s) "
    "RETURNING id, name, price::float AS price, stock, category_id"
)
_UPDATABLE_COLUMNS = frozenset({"name", "price", "stock", "category_id"})


class ProductRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    def list_page(self, *, page: int, per_page: int, category_id: int | None) -> Page[Product]:
        params = {"category_id": category_id, "limit": per_page, "offset": (page - 1) * per_page}
        with self._db.cursor() as cur:
            cur.execute(_COUNT, params)
            total = cur.fetchone()["n"]
            cur.execute(_LIST_PAGE, params)
            items = [Product(**row) for row in cur.fetchall()]
        return Page(items=items, total=total, page=page, per_page=per_page)

    def list_all(self, category_id: int | None = None) -> list[Product]:
        with self._db.cursor() as cur:
            cur.execute(_LIST_ALL, {"category_id": category_id})
            return [Product(**row) for row in cur.fetchall()]

    def get(self, product_id: int) -> Product | None:
        with self._db.cursor() as cur:
            cur.execute(_GET, (product_id,))
            row = cur.fetchone()
        return Product(**row) if row else None

    def create(self, *, name: str, price: float, stock: int, category_id: int) -> Product:
        try:
            with self._db.cursor(commit=True) as cur:
                cur.execute(_INSERT, (name, price, stock, category_id))
                return Product(**cur.fetchone())
        except pg_errors.ForeignKeyViolation as exc:
            raise UnknownCategoryError() from exc

    def update(self, product_id: int, changes: Mapping[str, Any]) -> Product | None:
        unknown = set(changes) - _UPDATABLE_COLUMNS
        if unknown:
            raise ValueError(f"Columns not updatable: {sorted(unknown)}")
        assignments = sql.SQL(", ").join(
            sql.SQL("{} = %s").format(sql.Identifier(column)) for column in changes
        )
        query = sql.SQL("UPDATE products SET {assignments} WHERE id = %s RETURNING {columns}").format(
            assignments=assignments, columns=sql.SQL(_COLUMNS)
        )
        try:
            with self._db.cursor(commit=True) as cur:
                cur.execute(query, (*changes.values(), product_id))
                row = cur.fetchone()
        except pg_errors.ForeignKeyViolation as exc:
            raise UnknownCategoryError() from exc
        return Product(**row) if row else None

    def delete(self, product_id: int) -> bool:
        try:
            with self._db.cursor(commit=True) as cur:
                cur.execute("DELETE FROM products WHERE id = %s", (product_id,))
                return cur.rowcount > 0
        except pg_errors.ForeignKeyViolation as exc:
            raise ProductInUseError() from exc

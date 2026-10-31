"""Persistence for orders (read-only)."""

from collections import defaultdict

from app.database import Database
from app.domain.models import Order, OrderItem

_ORDER_SELECT = (
    "SELECT id, customer_id, order_date::text AS order_date, status FROM orders "
    "WHERE (%(order_id)s::int IS NULL OR id = %(order_id)s) "
    "AND (%(customer_id)s::int IS NULL OR customer_id = %(customer_id)s) ORDER BY id"
)


class OrderRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    def list_orders(self, *, customer_id: int | None = None) -> list[Order]:
        """Orders of one customer, or of everyone when ``customer_id`` is None."""
        return self._load(order_id=None, customer_id=customer_id)

    def get(self, order_id: int) -> Order | None:
        orders = self._load(order_id=order_id, customer_id=None)
        return orders[0] if orders else None

    def _load(self, *, order_id: int | None, customer_id: int | None) -> list[Order]:
        with self._db.cursor() as cur:
            cur.execute(_ORDER_SELECT, {"order_id": order_id, "customer_id": customer_id})
            rows = cur.fetchall()
            if not rows:
                return []
            # One query for all items (avoids an N+1 query per order).
            cur.execute(
                "SELECT order_id, product_id, quantity, unit_price::float AS unit_price "
                "FROM order_items WHERE order_id = ANY(%s) ORDER BY id",
                ([row["id"] for row in rows],),
            )
            items_by_order: dict[int, list[OrderItem]] = defaultdict(list)
            for item in cur.fetchall():
                items_by_order[item["order_id"]].append(
                    OrderItem(item["product_id"], item["quantity"], item["unit_price"])
                )
        return [Order(**row, items=tuple(items_by_order[row["id"]])) for row in rows]

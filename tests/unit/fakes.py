"""In-memory fakes used to unit-test services without a database."""

from collections.abc import Mapping
from dataclasses import asdict
from typing import Any

from app.domain.errors import ProductInUseError, UnknownCategoryError, UsernameTakenError
from app.domain.models import Order, Page, Product, User


class FakeProductRepository:
    def __init__(self, products: list[Product] | None = None, categories: set[int] | None = None) -> None:
        self.products = {p.id: p for p in (products or [])}
        self.categories = categories if categories is not None else {1, 2}
        self.protected: set[int] = set()  # product ids "used by orders"

    def list_page(self, *, page: int, per_page: int, category_id: int | None) -> Page[Product]:
        rows = self.list_all(category_id)
        start = (page - 1) * per_page
        return Page(items=rows[start : start + per_page], total=len(rows), page=page, per_page=per_page)

    def list_all(self, category_id: int | None = None) -> list[Product]:
        rows = sorted(self.products.values(), key=lambda p: p.id)
        return [p for p in rows if category_id is None or p.category_id == category_id]

    def get(self, product_id: int) -> Product | None:
        return self.products.get(product_id)

    def create(self, *, name: str, price: float, stock: int, category_id: int) -> Product:
        if category_id not in self.categories:
            raise UnknownCategoryError()
        new_id = max(self.products, default=0) + 1
        self.products[new_id] = Product(new_id, name, price, stock, category_id)
        return self.products[new_id]

    def update(self, product_id: int, changes: Mapping[str, Any]) -> Product | None:
        current = self.products.get(product_id)
        if current is None:
            return None
        if "category_id" in changes and changes["category_id"] not in self.categories:
            raise UnknownCategoryError()
        self.products[product_id] = Product(**(asdict(current) | dict(changes)))
        return self.products[product_id]

    def delete(self, product_id: int) -> bool:
        if product_id in self.protected:
            raise ProductInUseError()
        return self.products.pop(product_id, None) is not None


class FakeUserRepository:
    def __init__(self) -> None:
        self.users: dict[str, User] = {}

    def get_by_username(self, username: str) -> User | None:
        return self.users.get(username)

    def list_all(self) -> list[User]:
        return list(self.users.values())

    def create(self, *, username: str, password_hash: str, role: str = "customer") -> User:
        if username in self.users:
            raise UsernameTakenError()
        user = User(len(self.users) + 1, username, password_hash, role, None)
        self.users[username] = user
        return user


class FakeOrderRepository:
    def __init__(self, orders: list[Order]) -> None:
        self.orders = {o.id: o for o in orders}

    def list_orders(self, *, customer_id: int | None = None) -> list[Order]:
        return [o for o in self.orders.values() if customer_id is None or o.customer_id == customer_id]

    def get(self, order_id: int) -> Order | None:
        return self.orders.get(order_id)

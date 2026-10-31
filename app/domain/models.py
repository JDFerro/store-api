"""Domain entities: plain, immutable data holders with no framework dependencies."""

from dataclasses import dataclass
from typing import Generic, Literal, TypeVar

Role = Literal["admin", "customer"]
ROLE_ADMIN: Role = "admin"
ROLE_CUSTOMER: Role = "customer"

T = TypeVar("T")


@dataclass(frozen=True, slots=True)
class Category:
    id: int
    name: str
    description: str | None


@dataclass(frozen=True, slots=True)
class Product:
    id: int
    name: str
    price: float
    stock: int
    category_id: int


@dataclass(frozen=True, slots=True)
class OrderItem:
    product_id: int
    quantity: int
    unit_price: float


@dataclass(frozen=True, slots=True)
class Order:
    id: int
    customer_id: int
    order_date: str
    status: str
    items: tuple[OrderItem, ...]

    @property
    def total(self) -> float:
        return sum(item.quantity * item.unit_price for item in self.items)


@dataclass(frozen=True, slots=True)
class User:
    id: int
    username: str
    password_hash: str
    role: str
    customer_id: int | None


@dataclass(frozen=True, slots=True)
class Page(Generic[T]):
    items: list[T]
    total: int
    page: int
    per_page: int

    @property
    def total_pages(self) -> int:
        return max(1, -(-self.total // self.per_page))  # ceiling division

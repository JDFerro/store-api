"""Product use cases and business rules."""

from collections.abc import Mapping
from typing import Any

from app.domain.errors import BadRequestError, EmptyUpdateError, ProductNotFoundError
from app.domain.models import Page, Product
from app.repositories.products import ProductRepository


def _validate_fields(fields: Mapping[str, Any]) -> None:
    """Business rules, enforced here so REST and GraphQL behave identically."""
    if "name" in fields and not str(fields["name"]).strip():
        raise BadRequestError("name must not be empty")
    if "price" in fields and fields["price"] <= 0:
        raise BadRequestError("price must be greater than 0")
    if "stock" in fields and fields["stock"] < 0:
        raise BadRequestError("stock must be greater than or equal to 0")


class ProductService:
    def __init__(self, products: ProductRepository) -> None:
        self._products = products

    def list_page(self, *, page: int, per_page: int, category_id: int | None) -> Page[Product]:
        return self._products.list_page(page=page, per_page=per_page, category_id=category_id)

    def list_all(self, category_id: int | None = None) -> list[Product]:
        return self._products.list_all(category_id)

    def get(self, product_id: int) -> Product:
        product = self._products.get(product_id)
        if product is None:
            raise ProductNotFoundError()
        return product

    def create(self, *, name: str, price: float, stock: int, category_id: int) -> Product:
        _validate_fields({"name": name, "price": price, "stock": stock})
        return self._products.create(name=name.strip(), price=price, stock=stock, category_id=category_id)

    def update(self, product_id: int, changes: Mapping[str, Any]) -> Product:
        """Partial update (PATCH semantics): only the given fields change."""
        if not changes:
            raise EmptyUpdateError()
        if any(value is None for value in changes.values()):
            raise BadRequestError("Fields cannot be null")
        _validate_fields(changes)
        product = self._products.update(product_id, changes)
        if product is None:
            raise ProductNotFoundError()
        return product

    def delete(self, product_id: int) -> None:
        if not self._products.delete(product_id):
            raise ProductNotFoundError()

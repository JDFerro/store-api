"""GraphQL schema (Strawberry).

Resolvers contain no business logic: they call the same services as the REST
routers, and are protected by the same JWT authentication and roles.
Queries need any authenticated user; mutations need the admin role.
"""

import strawberry
from strawberry.permission import BasePermission

from app.container import Container
from app.domain import models
from app.domain.errors import ProductNotFoundError
from app.domain.models import ROLE_ADMIN, User


def get_container(info: strawberry.Info) -> Container:
    return info.context["request"].app.state.container


def current_user(info: strawberry.Info) -> User | None:
    header = info.context["request"].headers.get("authorization", "")
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token:
        return None
    return get_container(info).auth.authenticate_token(token)


class IsAuthenticated(BasePermission):
    message = "Not authenticated: send Authorization: Bearer <token>"

    def has_permission(self, source, info: strawberry.Info, **kwargs) -> bool:
        return current_user(info) is not None


class IsAdmin(BasePermission):
    message = "Forbidden: admin role required"

    def has_permission(self, source, info: strawberry.Info, **kwargs) -> bool:
        user = current_user(info)
        return user is not None and user.role == ROLE_ADMIN


@strawberry.type
class Category:
    id: int
    name: str
    description: str | None

    @classmethod
    def from_domain(cls, category: models.Category) -> "Category":
        return cls(id=category.id, name=category.name, description=category.description)

    @strawberry.field
    def products(self, info: strawberry.Info) -> list["Product"]:
        """Nested resolver: category -> its products."""
        return [Product.from_domain(p) for p in get_container(info).products.list_all(self.id)]


@strawberry.type
class Product:
    id: int
    name: str
    price: float
    stock: int
    category_id: int

    @classmethod
    def from_domain(cls, product: models.Product) -> "Product":
        return cls(
            id=product.id,
            name=product.name,
            price=product.price,
            stock=product.stock,
            category_id=product.category_id,
        )

    @strawberry.field
    def category(self, info: strawberry.Info) -> Category | None:
        """Nested resolver: product -> its category."""
        category = get_container(info).categories.get(self.category_id)
        return Category.from_domain(category) if category else None


@strawberry.type
class Query:
    @strawberry.field(permission_classes=[IsAuthenticated])
    def products(self, info: strawberry.Info, category_id: int | None = None) -> list[Product]:
        return [Product.from_domain(p) for p in get_container(info).products.list_all(category_id)]

    @strawberry.field(permission_classes=[IsAuthenticated])
    def product(self, info: strawberry.Info, id: int) -> Product | None:
        try:
            return Product.from_domain(get_container(info).products.get(id))
        except ProductNotFoundError:
            return None

    @strawberry.field(permission_classes=[IsAuthenticated])
    def categories(self, info: strawberry.Info) -> list[Category]:
        return [Category.from_domain(c) for c in get_container(info).categories.list_all()]


@strawberry.type
class Mutation:
    @strawberry.mutation(permission_classes=[IsAdmin])
    def create_product(
        self, info: strawberry.Info, name: str, price: float, stock: int, category_id: int
    ) -> Product:
        product = get_container(info).products.create(
            name=name, price=price, stock=stock, category_id=category_id
        )
        return Product.from_domain(product)

    @strawberry.mutation(permission_classes=[IsAdmin])
    def update_stock(self, info: strawberry.Info, id: int, new_stock: int) -> Product | None:
        try:
            return Product.from_domain(get_container(info).products.update(id, {"stock": new_stock}))
        except ProductNotFoundError:
            return None


schema = strawberry.Schema(query=Query, mutation=Mutation)

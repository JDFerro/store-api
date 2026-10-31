"""Composition root: the one place where concrete objects are wired together.

Everything else receives its collaborators through constructors
(dependency injection), which is what makes the services unit-testable with
fakes.
"""

from dataclasses import dataclass

from app.config import Settings
from app.database import Database
from app.repositories.categories import CategoryRepository
from app.repositories.orders import OrderRepository
from app.repositories.products import ProductRepository
from app.repositories.users import UserRepository
from app.security.passwords import PasswordHasher
from app.security.rate_limit import LoginRateLimiter
from app.security.tokens import TokenService
from app.services.auth import AuthService
from app.services.categories import CategoryService
from app.services.orders import OrderService
from app.services.products import ProductService


@dataclass
class Container:
    settings: Settings
    db: Database
    products: ProductService
    categories: CategoryService
    orders: OrderService
    auth: AuthService

    def close(self) -> None:
        self.db.close()


def build_auth_service(settings: Settings, users: UserRepository) -> AuthService:
    return AuthService(
        users=users,
        hasher=PasswordHasher(rounds=settings.bcrypt_rounds),
        tokens=TokenService(
            secret=settings.jwt_secret.get_secret_value(),
            algorithm=settings.jwt_algorithm,
            expire_minutes=settings.access_token_expire_minutes,
        ),
        limiter=LoginRateLimiter(
            max_attempts=settings.login_max_attempts, lock_seconds=settings.login_lock_seconds
        ),
    )


def build_container(settings: Settings) -> Container:
    db = Database(settings)
    return Container(
        settings=settings,
        db=db,
        products=ProductService(ProductRepository(db)),
        categories=CategoryService(CategoryRepository(db)),
        orders=OrderService(OrderRepository(db)),
        auth=build_auth_service(settings, UserRepository(db)),
    )

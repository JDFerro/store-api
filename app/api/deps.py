"""FastAPI dependencies: container access, authentication and role checks."""

from collections.abc import Callable

from fastapi import Depends, Request
from fastapi.security import OAuth2PasswordBearer

from app.container import Container
from app.domain.errors import ForbiddenError, InvalidTokenError
from app.domain.models import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/v1/auth/login")


def get_container(request: Request) -> Container:
    return request.app.state.container


def get_current_user(
    token: str = Depends(oauth2_scheme), container: Container = Depends(get_container)
) -> User:
    """Protects any endpoint that depends on it (401 when the token is not valid)."""
    user = container.auth.authenticate_token(token)
    if user is None:
        raise InvalidTokenError()
    return user


def require_role(*allowed_roles: str) -> Callable[[User], User]:
    """RBAC: 401 when not logged in, 403 when logged in with the wrong role."""

    def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed_roles:
            raise ForbiddenError()
        return user

    return checker

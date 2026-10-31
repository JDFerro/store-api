from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm

from app.api.deps import get_container, get_current_user
from app.api.schemas import MeOut, RegisteredOut, RegisterIn, TokenOut
from app.container import Container
from app.domain.models import User

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])


@router.post("/register", response_model=RegisteredOut, status_code=201)
def register(data: RegisterIn, container: Container = Depends(get_container)):
    """Register a user with the *customer* role (the role never comes from the client)."""
    user = container.auth.register(data.username, data.password)
    return RegisteredOut(username=user.username, role=user.role)


@router.post("/login", response_model=TokenOut)
def login(form: OAuth2PasswordRequestForm = Depends(), container: Container = Depends(get_container)):
    """OAuth2 *password* flow: username + password -> short-lived JWT access token."""
    token = container.auth.login(form.username, form.password)
    return TokenOut(access_token=token, expires_in_minutes=container.auth.token_expire_minutes)


@router.get("/me", response_model=MeOut)
def me(user: User = Depends(get_current_user)):
    """Return the owner of the token (never the password hash)."""
    return MeOut(username=user.username, role=user.role)

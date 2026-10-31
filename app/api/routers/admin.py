from fastapi import APIRouter, Depends

from app.api.deps import get_container, require_role
from app.api.schemas import UserAdminOut
from app.container import Container
from app.domain.models import ROLE_ADMIN

router = APIRouter(prefix="/api/v1/admin", tags=["Administration"])


@router.get("/users", response_model=list[UserAdminOut], dependencies=[Depends(require_role(ROLE_ADMIN))])
def list_users(container: Container = Depends(get_container)):
    """ADMIN only. The password hash is never returned."""
    return container.auth.list_users()

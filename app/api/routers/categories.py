from fastapi import APIRouter, Depends

from app.api.deps import get_container, get_current_user
from app.api.schemas import CategoryOut
from app.container import Container

router = APIRouter(prefix="/api/v1/categories", tags=["Categories"], dependencies=[Depends(get_current_user)])


@router.get("", response_model=list[CategoryOut])
def list_categories(container: Container = Depends(get_container)):
    """List all categories (any authenticated user)."""
    return container.categories.list_all()

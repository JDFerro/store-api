from fastapi import APIRouter, Depends

from app.api.deps import get_container, get_current_user
from app.api.schemas import OrderOut
from app.container import Container
from app.domain.models import User

router = APIRouter(prefix="/api/v1/orders", tags=["Orders"])


@router.get("", response_model=list[OrderOut])
def list_my_orders(user: User = Depends(get_current_user), container: Container = Depends(get_container)):
    """A customer sees only their own orders; an admin sees all of them."""
    return container.orders.list_for(user)


@router.get("/{order_id}", response_model=OrderOut)
def get_order(
    order_id: int,
    user: User = Depends(get_current_user),
    container: Container = Depends(get_container),
):
    """Owner or admin only (IDOR protection). A foreign order answers 404."""
    return container.orders.get_for(user, order_id)

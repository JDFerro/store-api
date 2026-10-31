"""Order use cases, including the ownership rules that prevent IDOR."""

from app.domain.errors import OrderNotFoundError
from app.domain.models import ROLE_ADMIN, Order, User
from app.repositories.orders import OrderRepository


class OrderService:
    def __init__(self, orders: OrderRepository) -> None:
        self._orders = orders

    def list_for(self, user: User) -> list[Order]:
        """Admins see every order; customers only their own."""
        if user.role == ROLE_ADMIN:
            return self._orders.list_orders()
        if user.customer_id is None:
            return []
        return self._orders.list_orders(customer_id=user.customer_id)

    def get_for(self, user: User, order_id: int) -> Order:
        """IDOR protection: only the owner or an admin can read an order.

        A foreign order is reported as *not found* (404, not 403) so the
        response does not reveal that the order exists.
        """
        order = self._orders.get(order_id)
        if order is None:
            raise OrderNotFoundError()
        if user.role != ROLE_ADMIN and order.customer_id != user.customer_id:
            raise OrderNotFoundError()
        return order

import pytest

from app.domain.errors import OrderNotFoundError
from app.domain.models import Order, OrderItem, User
from app.services.orders import OrderService

from .fakes import FakeOrderRepository

ITEM = (OrderItem(1, 1, 10.0),)
ORDERS = [Order(1, 1, "d", "paid", ITEM), Order(2, 1, "d", "paid", ITEM), Order(3, 2, "d", "paid", ITEM)]
ADMIN = User(1, "admin", "h", "admin", None)
JUAN = User(2, "juan", "h", "customer", 1)
NEWCOMER = User(3, "new", "h", "customer", None)


@pytest.fixture
def service():
    return OrderService(FakeOrderRepository(ORDERS))


def test_customer_lists_only_their_orders(service):
    assert [o.id for o in service.list_for(JUAN)] == [1, 2]


def test_admin_lists_every_order(service):
    assert len(service.list_for(ADMIN)) == 3


def test_customer_without_a_customer_record_sees_nothing(service):
    assert service.list_for(NEWCOMER) == []


def test_owner_and_admin_can_read_an_order(service):
    assert service.get_for(JUAN, 1).id == 1
    assert service.get_for(ADMIN, 3).id == 3


def test_foreign_order_looks_like_it_does_not_exist(service):
    with pytest.raises(OrderNotFoundError):
        service.get_for(JUAN, 3)  # IDOR attempt
    with pytest.raises(OrderNotFoundError):
        service.get_for(JUAN, 999)

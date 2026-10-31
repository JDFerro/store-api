from app.domain.models import Order, OrderItem, Page


def test_page_total_pages_rounds_up_and_is_at_least_one():
    assert Page(items=[], total=11, page=1, per_page=5).total_pages == 3
    assert Page(items=[], total=10, page=1, per_page=5).total_pages == 2
    assert Page(items=[], total=0, page=1, per_page=5).total_pages == 1


def test_order_total_sums_quantity_times_unit_price():
    order = Order(1, 1, "2026-01-01", "paid", (OrderItem(1, 2, 10.5), OrderItem(2, 1, 4.0)))
    assert order.total == 25.0

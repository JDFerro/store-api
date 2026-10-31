import pytest

from app.domain.errors import (
    BadRequestError,
    EmptyUpdateError,
    ProductInUseError,
    ProductNotFoundError,
    UnknownCategoryError,
)
from app.domain.models import Product
from app.services.products import ProductService

from .fakes import FakeProductRepository


@pytest.fixture
def repo():
    return FakeProductRepository(
        [Product(i, f"Product {i}", 10.0 * i, i, 1 if i <= 3 else 2) for i in range(1, 8)]
    )


@pytest.fixture
def service(repo):
    return ProductService(repo)


def test_list_page_paginates_and_filters(service):
    page = service.list_page(page=2, per_page=3, category_id=None)
    assert [p.id for p in page.items] == [4, 5, 6]
    assert page.total == 7 and page.total_pages == 3
    assert service.list_page(page=1, per_page=5, category_id=1).total == 3


def test_get_missing_product_raises(service):
    with pytest.raises(ProductNotFoundError):
        service.get(999)


def test_create_trims_the_name_and_returns_the_product(service):
    product = service.create(name="  Keyboard  ", price=99.0, stock=3, category_id=1)
    assert product.name == "Keyboard" and product.id == 8


@pytest.mark.parametrize(
    ("name", "price", "stock"),
    [("   ", 10, 1), ("ok", 0, 1), ("ok", -1, 1), ("ok", 10, -1)],
)
def test_create_enforces_business_rules(service, name, price, stock):
    with pytest.raises(BadRequestError):
        service.create(name=name, price=price, stock=stock, category_id=1)


def test_create_with_unknown_category_raises(service):
    with pytest.raises(UnknownCategoryError):
        service.create(name="x", price=1, stock=1, category_id=99)


def test_update_changes_only_the_given_fields(service):
    updated = service.update(1, {"stock": 77})
    assert updated.stock == 77 and updated.name == "Product 1"


def test_update_rejects_empty_and_null_changes(service):
    with pytest.raises(EmptyUpdateError):
        service.update(1, {})
    with pytest.raises(BadRequestError, match="null"):
        service.update(1, {"name": None})


def test_update_validates_values(service):
    with pytest.raises(BadRequestError):
        service.update(1, {"price": -5})


def test_update_missing_product_raises(service):
    with pytest.raises(ProductNotFoundError):
        service.update(999, {"stock": 1})


def test_delete_missing_product_raises(service):
    with pytest.raises(ProductNotFoundError):
        service.delete(999)


def test_delete_removes_the_product_and_propagates_conflicts(service, repo):
    service.delete(1)
    assert repo.get(1) is None
    repo.protected.add(2)
    with pytest.raises(ProductInUseError):
        service.delete(2)

"""Category use cases."""

from app.domain.models import Category
from app.repositories.categories import CategoryRepository


class CategoryService:
    def __init__(self, categories: CategoryRepository) -> None:
        self._categories = categories

    def list_all(self) -> list[Category]:
        return self._categories.list_all()

    def get(self, category_id: int) -> Category | None:
        return self._categories.get(category_id)

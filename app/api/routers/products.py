from fastapi import APIRouter, Depends, Query, Response, status

from app.api.deps import get_container, get_current_user, require_role
from app.api.schemas import ProductCreateIn, ProductOut, ProductPageOut, ProductUpdateIn
from app.container import Container
from app.domain.models import ROLE_ADMIN

router = APIRouter(prefix="/api/v1/products", tags=["Products"])
admin_only = Depends(require_role(ROLE_ADMIN))


@router.get("", response_model=ProductPageOut, dependencies=[Depends(get_current_user)])
def list_products(
    page: int = Query(1, ge=1, description="Page number (starts at 1)"),
    per_page: int = Query(5, ge=1, le=50, description="Results per page"),
    category_id: int | None = Query(None, description="Filter by category"),
    container: Container = Depends(get_container),
):
    """Paginated product list with an optional category filter (any authenticated user)."""
    result = container.products.list_page(page=page, per_page=per_page, category_id=category_id)
    return ProductPageOut(
        total=result.total,
        page=result.page,
        per_page=result.per_page,
        total_pages=result.total_pages,
        results=[ProductOut.model_validate(item) for item in result.items],
    )


@router.get("/{product_id}", response_model=ProductOut, dependencies=[Depends(get_current_user)])
def get_product(product_id: int, container: Container = Depends(get_container)):
    """Return one product. 404 if it does not exist."""
    return container.products.get(product_id)


@router.post("", response_model=ProductOut, status_code=status.HTTP_201_CREATED, dependencies=[admin_only])
def create_product(data: ProductCreateIn, container: Container = Depends(get_container)):
    """ADMIN only. Create a product; returns 201 with the new resource."""
    return container.products.create(**data.model_dump())


@router.patch("/{product_id}", response_model=ProductOut, dependencies=[admin_only])
def update_product(product_id: int, data: ProductUpdateIn, container: Container = Depends(get_container)):
    """ADMIN only. Partial update: only the fields sent are modified."""
    return container.products.update(product_id, data.model_dump(exclude_unset=True))


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[admin_only])
def delete_product(product_id: int, container: Container = Depends(get_container)):
    """ADMIN only. 204 on success; 409 if the product appears in existing orders."""
    container.products.delete(product_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

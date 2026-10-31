"""HTTP request/response schemas (Pydantic). They are the public contract that
Swagger documents; domain entities stay independent of them."""

from pydantic import BaseModel, ConfigDict, Field


class _FromDomain(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ProductOut(_FromDomain):
    id: int
    name: str
    price: float
    stock: int
    category_id: int


class ProductCreateIn(BaseModel):
    name: str = Field(..., min_length=1, max_length=120, examples=["Mechanical keyboard"])
    price: float = Field(..., gt=0, examples=[150000])
    stock: int = Field(..., ge=0, examples=[10])
    category_id: int = Field(..., examples=[1])


class ProductUpdateIn(BaseModel):
    """PATCH body: any field may be omitted; only the fields sent are changed."""

    name: str | None = Field(default=None, min_length=1, max_length=120)
    price: float | None = Field(default=None, gt=0)
    stock: int | None = Field(default=None, ge=0)
    category_id: int | None = None


class ProductPageOut(BaseModel):
    total: int
    page: int
    per_page: int
    total_pages: int
    results: list[ProductOut]


class CategoryOut(_FromDomain):
    id: int
    name: str
    description: str | None


class OrderItemOut(_FromDomain):
    product_id: int
    quantity: int
    unit_price: float


class OrderOut(_FromDomain):
    id: int
    customer_id: int
    order_date: str
    status: str
    total: float
    items: list[OrderItemOut]


class RegisterIn(BaseModel):
    username: str = Field(..., min_length=3, max_length=30, pattern=r"^[A-Za-z0-9_]+$")
    password: str = Field(..., min_length=8, max_length=72)
    # There is intentionally NO "role" field: accepting it would allow anyone
    # to register as admin (mass assignment / privilege escalation).


class RegisteredOut(BaseModel):
    username: str
    role: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"  # noqa: S105  (OAuth2 token type, not a secret)
    expires_in_minutes: int


class MeOut(BaseModel):
    username: str
    role: str


class UserAdminOut(_FromDomain):
    """Admin view of a user. The password hash is never exposed."""

    id: int
    username: str
    role: str
    customer_id: int | None


class HealthOut(BaseModel):
    status: str

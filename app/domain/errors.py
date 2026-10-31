"""Domain errors.

Services and repositories raise these exceptions; they know nothing about HTTP.
The API layer translates each *category* into a status code in one place
(``app.main``), and the GraphQL layer simply reports the message.
"""


class DomainError(Exception):
    """Base class for every expected, business-level error."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class NotFoundError(DomainError):
    """The requested resource does not exist (or must look as if it does not)."""


class BadRequestError(DomainError):
    """The request is well-formed but violates a business rule."""


class ConflictError(DomainError):
    """The operation conflicts with the current state of a resource."""


class AuthenticationError(DomainError):
    """The caller could not be identified."""


class AuthorizationError(DomainError):
    """The caller is identified but not allowed to do this."""


class TooManyAttemptsError(DomainError):
    def __init__(self, retry_after: int) -> None:
        super().__init__(f"Too many failed attempts. Try again in {retry_after} s")
        self.retry_after = retry_after


class ProductNotFoundError(NotFoundError):
    def __init__(self) -> None:
        super().__init__("Product not found")


class OrderNotFoundError(NotFoundError):
    def __init__(self) -> None:
        super().__init__("Order not found")


class UnknownCategoryError(BadRequestError):
    def __init__(self) -> None:
        super().__init__("category_id does not exist")


class EmptyUpdateError(BadRequestError):
    def __init__(self) -> None:
        super().__init__("No fields to update")


class ProductInUseError(ConflictError):
    def __init__(self) -> None:
        super().__init__("Product is used by existing orders")


class UsernameTakenError(ConflictError):
    def __init__(self) -> None:
        super().__init__("Username already exists")


class InvalidCredentialsError(AuthenticationError):
    def __init__(self) -> None:
        # Deliberately generic: never reveal whether the user or the password failed.
        super().__init__("Invalid credentials")


class InvalidTokenError(AuthenticationError):
    def __init__(self) -> None:
        super().__init__("Invalid or expired token")


class ForbiddenError(AuthorizationError):
    def __init__(self) -> None:
        super().__init__("You do not have permission")

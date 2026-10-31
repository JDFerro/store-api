"""Application factory.

Run locally:   uvicorn app.main:create_app --factory --reload
Swagger UI:    http://127.0.0.1:8000/docs      (document: /swagger.json)
GraphQL:       http://127.0.0.1:8000/graphql
"""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from strawberry.fastapi import GraphQLRouter

from app.api.routers import admin, auth, categories, health, orders, products
from app.config import Settings, get_settings
from app.container import Container, build_container
from app.domain import errors
from app.graphql.schema import schema

logger = logging.getLogger(__name__)

# Error category -> HTTP status. One place, instead of try/except in every endpoint.
_STATUS_BY_ERROR: tuple[tuple[type[errors.DomainError], int], ...] = (
    (errors.NotFoundError, 404),
    (errors.BadRequestError, 400),
    (errors.ConflictError, 409),
    (errors.AuthenticationError, 401),
    (errors.AuthorizationError, 403),
    (errors.TooManyAttemptsError, 429),
)


def _register_error_handlers(app: FastAPI) -> None:
    async def handle_domain_error(request: Request, exc: errors.DomainError) -> JSONResponse:
        status_code = next(code for kind, code in _STATUS_BY_ERROR if isinstance(exc, kind))
        headers: dict[str, str] = {}
        if isinstance(exc, errors.AuthenticationError):
            headers["WWW-Authenticate"] = "Bearer"
        if isinstance(exc, errors.TooManyAttemptsError):
            headers["Retry-After"] = str(exc.retry_after)
        return JSONResponse({"detail": exc.message}, status_code=status_code, headers=headers)

    app.add_exception_handler(errors.DomainError, handle_domain_error)


def create_app(settings: Settings | None = None, container: Container | None = None) -> FastAPI:
    """Build the application. ``container`` can be injected (tests); otherwise it is
    created at start-up from the settings and closed at shutdown."""
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.container = container or build_container(settings)
        logger.info("Application started (environment=%s)", settings.environment)
        try:
            yield
        finally:
            app.state.container.close()

    app = FastAPI(
        title="Store API",
        description="REST and GraphQL API over the 'tienda' PostgreSQL database, secured with "
        "JWT authentication, role-based authorization and OWASP protections.",
        version="1.0.0",
        docs_url="/docs",
        openapi_url="/swagger.json",
        lifespan=lifespan,
    )

    # CORS restricted to an allow-list (never "*" together with credentials).
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "no-store"
        return response

    _register_error_handlers(app)

    for router in (
        health.router,
        auth.router,
        admin.router,
        categories.router,
        products.router,
        orders.router,
    ):
        app.include_router(router)

    # The interactive GraphiQL console is a development aid: off in production.
    graphql_router = GraphQLRouter(schema, graphql_ide=None if settings.is_production else "graphiql")
    app.include_router(graphql_router, prefix="/graphql", include_in_schema=False)

    return app

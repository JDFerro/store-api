"""Application settings.

Every value comes from the environment (or a ``.env`` file / Docker secrets
directory). Secrets have NO default on purpose: the application refuses to
start if they are missing, and they are wrapped in ``SecretStr`` so they never
show up in logs, ``repr()`` output or tracebacks.

Resolution order (highest priority first):
    1. Values passed explicitly to ``Settings(...)`` (used by the tests)
    2. Environment variables
    3. ``.env`` file in the working directory (local development only)
    4. Files in ``/run/secrets`` (Docker / Kubernetes secrets)
"""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_SECRETS_DIR = Path("/run/secrets")
MIN_JWT_SECRET_LENGTH = 32


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        secrets_dir=_SECRETS_DIR if _SECRETS_DIR.is_dir() else None,
        case_sensitive=False,
        extra="ignore",
    )

    environment: Literal["development", "test", "production"] = "development"

    # --- PostgreSQL -------------------------------------------------------
    db_host: str = "localhost"
    db_port: int = Field(5432, ge=1, le=65535)
    db_name: str = "tienda"
    db_user: str = "postgres"
    db_password: SecretStr  # required, no default
    db_pool_min: int = Field(1, ge=1)
    db_pool_max: int = Field(10, ge=1)

    # --- Authentication ---------------------------------------------------
    jwt_secret: SecretStr  # required, no default
    jwt_algorithm: Literal["HS256"] = "HS256"
    access_token_expire_minutes: int = Field(15, ge=1, le=1440)
    bcrypt_rounds: int = Field(12, ge=4, le=16)
    login_max_attempts: int = Field(5, ge=1)
    login_lock_seconds: int = Field(60, ge=1)

    # --- HTTP -------------------------------------------------------------
    cors_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    # --- Operations -------------------------------------------------------
    seed_demo_users: bool = False

    @field_validator("jwt_secret")
    @classmethod
    def _jwt_secret_is_long_enough(cls, value: SecretStr) -> SecretStr:
        if len(value.get_secret_value()) < MIN_JWT_SECRET_LENGTH:
            raise ValueError(f"JWT_SECRET must have at least {MIN_JWT_SECRET_LENGTH} characters")
        return value

    @property
    def is_production(self) -> bool:
        return self.environment == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]  # required fields come from the environment

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import AnyHttpUrl, Field, SecretStr, TypeAdapter, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError

BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_ROOT / ".env", env_file_encoding="utf-8", extra="ignore", hide_input_in_errors=True
    )

    app_env: Literal["development", "test", "production"] = "development"
    database_url: str = ""
    secret_key: SecretStr = SecretStr("")
    mcp_token: SecretStr = SecretStr("")
    frontend_url: str = "http://localhost:5173"
    mcp_allowed_hosts: list[str] = Field(default_factory=lambda: [
        "127.0.0.1", "127.0.0.1:*", "localhost", "localhost:*", "[::1]", "[::1]:*"
    ])
    mcp_allowed_origins: list[str] = Field(default_factory=lambda: [
        "http://localhost:5173", "http://localhost:6274", "http://127.0.0.1:6274"
    ])

    @field_validator("mcp_allowed_hosts")
    @classmethod
    def validate_mcp_hosts(cls, values):
        if not values or any(not value or value == "*" or "/" in value for value in values):
            raise ValueError("MCP_ALLOWED_HOSTS requires explicit hostnames, optionally with :* ports")
        return values

    @field_validator("mcp_allowed_origins")
    @classmethod
    def validate_mcp_origins(cls, values):
        return [cls.validate_frontend_origin(value) for value in values]

    @field_validator("frontend_url")
    @classmethod
    def validate_frontend_origin(cls, value: str) -> str:
        url = TypeAdapter(AnyHttpUrl).validate_python(value)
        if url.username or url.password or url.query or url.fragment or url.path not in (None, "/"):
            raise ValueError("FRONTEND_URL must be a single HTTP(S) origin without credentials or path")
        return str(url).rstrip("/")

    @model_validator(mode="after")
    def configure_database(self) -> "Settings":
        if not self.database_url.strip():
            if self.app_env == "production":
                raise ValueError("DATABASE_URL is required in production")
            self.database_url = f"sqlite:///{(BACKEND_ROOT / 'visitflow.db').as_posix()}"
        try:
            url = make_url(self.database_url.strip())
        except (ArgumentError, ValueError):
            raise ValueError("DATABASE_URL must be a valid SQLAlchemy database URL") from None
        if url.drivername in ("postgres", "postgresql"):
            url = url.set(drivername="postgresql+psycopg")
        if url.drivername not in ("sqlite", "postgresql+psycopg"):
            raise ValueError("Use SQLite locally or PostgreSQL with psycopg")
        if self.app_env == "production" and url.get_backend_name() != "postgresql":
            raise ValueError("Production requires PostgreSQL")
        self.database_url = url.render_as_string(hide_password=False)
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()

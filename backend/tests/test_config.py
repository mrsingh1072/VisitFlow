import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine, text

from app.core.config import Settings
from app.database.base import Base


def test_blank_database_uses_local_fallback():
    settings = Settings(_env_file=None, app_env="development", database_url="")
    assert settings.database_url.startswith("sqlite:///")
    engine = create_engine("sqlite:///:memory:")
    with engine.connect() as connection:
        assert connection.execute(text("SELECT 1")).scalar_one() == 1
    engine.dispose()
    assert set(Base.metadata.tables) == {"leads", "site_visits", "followups", "users", "auth_sessions", "auth_throttles"}


@pytest.mark.parametrize("database_url", ["", "sqlite:///:memory:"])
def test_production_requires_postgres(database_url):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, app_env="production", database_url=database_url)


def test_postgres_driver_normalization():
    settings = Settings(_env_file=None, app_env="production", database_url="postgresql://localhost/visitflow")
    assert settings.database_url == "postgresql+psycopg://localhost/visitflow"


def test_cors_origin_rejects_wildcard():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, frontend_url="*")

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Optional

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    app_name: str = "Quant Trade System"
    secret_key: str = "change-this-dev-secret"
    openai_api_key: Optional[str] = None
    database_url: str = f"sqlite:///{BACKEND_ROOT / 'storage' / 'app.db'}"
    upload_dir: Path = BACKEND_ROOT / "storage" / "uploads"
    strategy_dir: Path = BACKEND_ROOT / "storage" / "strategies"
    tdengine_dsn: Optional[str] = None

    model_config = SettingsConfigDict(env_file=BACKEND_ROOT / ".env", env_prefix="QTS_")

    @model_validator(mode="after")
    def resolve_backend_paths(self) -> "Settings":
        self.upload_dir = resolve_path(self.upload_dir)
        self.strategy_dir = resolve_path(self.strategy_dir)
        self.database_url = resolve_sqlite_url(self.database_url)
        return self


def resolve_path(path: Path) -> Path:
    return path if path.is_absolute() else BACKEND_ROOT / path


def resolve_sqlite_url(database_url: str) -> str:
    prefix = "sqlite:///"
    if not database_url.startswith(prefix):
        return database_url
    raw_path = database_url[len(prefix) :]
    if raw_path == ":memory:" or raw_path.startswith("/"):
        return database_url
    return f"{prefix}{BACKEND_ROOT / raw_path}"




@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    settings.strategy_dir.mkdir(parents=True, exist_ok=True)
    return settings

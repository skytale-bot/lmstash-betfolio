from __future__ import annotations

import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    database_path: Path
    host: str = "127.0.0.1"
    port: int = 8000
    mcp_path: str = "/mcp"
    dev_mode: bool = False
    csrf_secret: str = field(default_factory=lambda: secrets.token_urlsafe(32))
    allowed_hosts: tuple[str, ...] = ("127.0.0.1", "localhost", "testserver")
    cors_origins: tuple[str, ...] = ()
    log_level: str = "INFO"


def load_settings() -> Settings:
    database_path = Path(os.getenv("BETFOLIO_DB", ".betfolio/betfolio.sqlite3"))
    host = os.getenv("BETFOLIO_HOST", "127.0.0.1")
    return Settings(
        database_path=database_path,
        host=host,
        port=int(os.getenv("BETFOLIO_PORT", os.getenv("PORT", "8000"))),
        mcp_path=os.getenv("BETFOLIO_MCP_PATH", "/mcp"),
        dev_mode=_env_bool("BETFOLIO_DEV", default=False),
        csrf_secret=os.getenv("BETFOLIO_CSRF_SECRET") or secrets.token_urlsafe(32),
        allowed_hosts=_allowed_hosts(host, os.getenv("BETFOLIO_ALLOWED_HOSTS")),
        cors_origins=_csv_tuple(os.getenv("BETFOLIO_CORS_ORIGINS")),
        log_level=os.getenv("BETFOLIO_LOG_LEVEL", "INFO").upper(),
    )


def _env_bool(name: str, *, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _allowed_hosts(host: str, value: str | None) -> tuple[str, ...]:
    if value:
        hosts = _csv_tuple(value)
        return hosts or ("127.0.0.1", "localhost", "testserver")
    defaults = {"127.0.0.1", "localhost", "testserver", host}
    return tuple(sorted(defaults))


def _csv_tuple(value: str | None) -> tuple[str, ...]:
    if not value:
        return ()
    return tuple(item.strip() for item in value.split(",") if item.strip())

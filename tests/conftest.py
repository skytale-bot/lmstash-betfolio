from __future__ import annotations

from pathlib import Path

import pytest

from betfolio.app import create_app, create_mcp_server, create_service
from betfolio.auth import AuthService
from betfolio.config import Settings


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    return tmp_path / "betfolio.sqlite3"


@pytest.fixture
def service(db_path: Path):
    base = create_service(db_path)
    user = AuthService(base.db, Settings(database_path=db_path)).register_user(
        "test@example.com",
        "Test User",
        "correct horse password",
    )
    return base.with_user(user.id)


@pytest.fixture
def mcp_server(service):
    return create_mcp_server(service)


@pytest.fixture
def web_app(db_path: Path):
    app = create_app(Settings(database_path=db_path, dev_mode=False))
    user = app.state.betfolio_auth.register_user(
        "web@example.com",
        "Web User",
        "correct horse password",
    )
    app.state.betfolio_service = app.state.betfolio_service.with_user(user.id)
    return app

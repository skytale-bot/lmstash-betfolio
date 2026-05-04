from __future__ import annotations

from pathlib import Path

import pytest

from betfolio.app import create_app, create_mcp_server, create_service
from betfolio.config import Settings


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    return tmp_path / "betfolio.sqlite3"


@pytest.fixture
def service(db_path: Path):
    return create_service(db_path)


@pytest.fixture
def mcp_server(service):
    return create_mcp_server(service)


@pytest.fixture
def web_app(db_path: Path):
    return create_app(Settings(database_path=db_path, dev_mode=False))

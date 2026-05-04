from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    database_path: Path
    host: str = "127.0.0.1"
    port: int = 8000
    mcp_path: str = "/mcp"
    dev_mode: bool = True


def load_settings() -> Settings:
    database_path = Path(os.getenv("BETFOLIO_DB", ".betfolio/betfolio.sqlite3"))
    return Settings(
        database_path=database_path,
        host=os.getenv("BETFOLIO_HOST", "127.0.0.1"),
        port=int(os.getenv("BETFOLIO_PORT", "8000")),
        mcp_path=os.getenv("BETFOLIO_MCP_PATH", "/mcp"),
        dev_mode=os.getenv("BETFOLIO_DEV", "1") not in {"0", "false", "False"},
    )

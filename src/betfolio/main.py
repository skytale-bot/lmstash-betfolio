from __future__ import annotations

import logging

import uvicorn

from betfolio.app import create_app
from betfolio.config import load_settings

settings = load_settings()
app = create_app(settings)
logger = logging.getLogger("betfolio")


def main() -> None:
    logging.basicConfig(
        level=settings.log_level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    logger.info(
        "Starting Betfolio host=%s port=%s mcp_path=%s dev_mode=%s db=%s",
        settings.host,
        settings.port,
        settings.mcp_path,
        settings.dev_mode,
        settings.database_path,
    )
    uvicorn.run(
        "betfolio.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.dev_mode,
    )


if __name__ == "__main__":
    main()

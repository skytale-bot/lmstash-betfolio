from __future__ import annotations

import uvicorn

from betfolio.app import create_app
from betfolio.config import load_settings

settings = load_settings()
app = create_app(settings)


def main() -> None:
    uvicorn.run(
        "betfolio.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.dev_mode,
    )


if __name__ == "__main__":
    main()

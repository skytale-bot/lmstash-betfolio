from __future__ import annotations


class BetfolioError(Exception):
    pass


class NotFoundError(BetfolioError):
    pass


class ValidationError(BetfolioError):
    def __init__(self, message: str, missing: list[str] | None = None) -> None:
        super().__init__(message)
        self.missing = missing or []

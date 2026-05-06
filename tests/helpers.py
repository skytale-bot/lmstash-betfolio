from __future__ import annotations

from typing import Any

from starlette.testclient import TestClient

from betfolio.security import CSRF_COOKIE_NAME, CSRF_FORM_FIELD


class CsrfTestClient(TestClient):
    def post(self, url: str, *args: Any, **kwargs: Any) -> Any:  # type: ignore[override]
        data = kwargs.get("data")
        if data is None:
            data = {}
        if isinstance(data, dict) and CSRF_FORM_FIELD not in data:
            token = self.cookies.get(CSRF_COOKIE_NAME)
            if token is None:
                self.get("/today")
                token = self.cookies.get(CSRF_COOKIE_NAME)
            kwargs["data"] = {**data, CSRF_FORM_FIELD: token or ""}
        return super().post(url, *args, **kwargs)

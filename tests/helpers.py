from __future__ import annotations

from typing import Any

from starlette.testclient import TestClient

from betfolio.security import CSRF_COOKIE_NAME, CSRF_FORM_FIELD


class CsrfTestClient(TestClient):
    def __init__(self, *args: Any, auto_login: bool = True, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        if auto_login:
            self.get("/register")
            response = self.post(
                "/login",
                data={
                    "email": "web@example.com",
                    "password": "correct horse password",
                    "next": "/today",
                },
                follow_redirects=False,
            )
            if response.status_code != 303:
                self.post(
                    "/register",
                    data={
                        "email": "web@example.com",
                        "display_name": "Web User",
                        "password": "correct horse password",
                    },
                    follow_redirects=False,
                )

    def register_user(self, email: str, display_name: str = "User") -> None:
        self.get("/register")
        self.post(
            "/register",
            data={
                "email": email,
                "display_name": display_name,
                "password": "correct horse password",
            },
            follow_redirects=False,
        )

    def login_user(self, email: str) -> None:
        self.get("/login")
        self.post(
            "/login",
            data={
                "email": email,
                "password": "correct horse password",
                "next": "/today",
            },
            follow_redirects=False,
        )

    def post(self, url: str, *args: Any, **kwargs: Any) -> Any:  # type: ignore[override]
        if "json" in kwargs:
            return super().post(url, *args, **kwargs)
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

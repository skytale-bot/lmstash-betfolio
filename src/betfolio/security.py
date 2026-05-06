from __future__ import annotations

import hmac
import secrets
from collections.abc import Awaitable, Callable
from urllib.parse import parse_qs

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import PlainTextResponse, Response
from starlette.types import ASGIApp

CSRF_COOKIE_NAME = "betfolio_csrf"
CSRF_FORM_FIELD = "_csrf_token"
SAFE_METHODS = {"GET", "HEAD", "OPTIONS", "TRACE"}


class CsrfMiddleware(BaseHTTPMiddleware):
    def __init__(
        self,
        app: ASGIApp,
        *,
        secret: str,
        exclude_path_prefixes: tuple[str, ...] = (),
    ) -> None:
        super().__init__(app)
        self.secret = secret
        self.exclude_path_prefixes = exclude_path_prefixes

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        if self._is_excluded(request.url.path):
            return await call_next(request)

        if request.method in SAFE_METHODS:
            csrf_token = self._valid_cookie_token(request) or self._new_signed_token()
            request.state.csrf_token = csrf_token
            response = await call_next(request)
            self._set_cookie_if_needed(request, response, csrf_token)
            return response

        cookie_token = self._valid_cookie_token(request)
        form_token = await self._form_token(request)
        if cookie_token is None or not hmac.compare_digest(cookie_token, form_token):
            return PlainTextResponse("CSRF token is invalid.", status_code=403)

        request.state.csrf_token = cookie_token
        response = await call_next(request)
        self._set_cookie_if_needed(request, response, cookie_token)
        return response

    def _is_excluded(self, path: str) -> bool:
        return any(
            path == prefix or path.startswith(f"{prefix}/") for prefix in self.exclude_path_prefixes
        )

    def _valid_cookie_token(self, request: Request) -> str | None:
        token = request.cookies.get(CSRF_COOKIE_NAME)
        if token and self._verify_signed_token(token):
            return token
        return None

    async def _form_token(self, request: Request) -> str:
        body = await request.body()
        request._receive = _replay_body(body)  # noqa: SLF001
        content_type = request.headers.get("content-type", "")
        if "application/x-www-form-urlencoded" not in content_type:
            return ""
        values = parse_qs(body.decode(), keep_blank_values=True)
        return values.get(CSRF_FORM_FIELD, [""])[0]

    def _new_signed_token(self) -> str:
        token = secrets.token_urlsafe(32)
        signature = hmac.digest(self.secret.encode(), token.encode(), "sha256").hex()
        return f"{token}.{signature}"

    def _verify_signed_token(self, signed_token: str) -> bool:
        token, separator, signature = signed_token.partition(".")
        if not token or not separator or not signature:
            return False
        expected = hmac.digest(self.secret.encode(), token.encode(), "sha256").hex()
        return hmac.compare_digest(signature, expected)

    def _set_cookie_if_needed(self, request: Request, response: Response, token: str) -> None:
        if request.cookies.get(CSRF_COOKIE_NAME) == token:
            return
        response.set_cookie(
            CSRF_COOKIE_NAME,
            token,
            httponly=True,
            samesite="lax",
            secure=request.url.scheme == "https",
        )


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        response = await call_next(request)
        headers = response.headers
        headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; base-uri 'self'; form-action 'self'",
        )
        headers.setdefault("X-Content-Type-Options", "nosniff")
        headers.setdefault("X-Frame-Options", "DENY")
        headers.setdefault("Referrer-Policy", "same-origin")
        headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        return response


def csrf_context(request: Request) -> dict[str, str]:
    token = getattr(request.state, "csrf_token", "")
    csrf_input = f'<input type="hidden" name="{CSRF_FORM_FIELD}" value="{token}">'
    return {"csrf_token": token, "csrf_input": csrf_input}


def _replay_body(body: bytes) -> Callable[[], Awaitable[dict[str, object]]]:
    async def receive() -> dict[str, object]:
        return {"type": "http.request", "body": body, "more_body": False}

    return receive

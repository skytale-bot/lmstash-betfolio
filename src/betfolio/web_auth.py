from __future__ import annotations

from typing import Any
from urllib.parse import urlsplit

from fastmcp import FastMCP
from starlette.datastructures import FormData
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse, PlainTextResponse, RedirectResponse
from starlette.templating import Jinja2Templates

from betfolio.auth import (
    SESSION_COOKIE_NAME,
    AuthError,
    AuthService,
    authorization_redirect_uri,
)
from betfolio.config import Settings
from betfolio.errors import ValidationError


def register_auth_routes(
    mcp: FastMCP,
    auth: AuthService,
    settings: Settings,
    templates: Jinja2Templates,
) -> None:
    @mcp.custom_route("/register", methods=["GET"])
    async def register(request: Request) -> HTMLResponse:
        return _auth_page(request, templates, "register.html", {"active": "account"})

    @mcp.custom_route("/register", methods=["POST"])
    async def register_post(request: Request) -> HTMLResponse | RedirectResponse:
        form = await request.form()
        try:
            user = auth.register_user(
                email=_form_text(form, "email"),
                display_name=_form_text(form, "display_name"),
                password=_form_text(form, "password"),
            )
            response = RedirectResponse("/chatgpt/connect", status_code=303)
            _set_session_cookie(request, response, auth.create_session(user.id), settings)
            return response
        except ValidationError as exc:
            return _auth_page(
                request,
                templates,
                "register.html",
                {"active": "account", "error": str(exc), "form": dict(form)},
            )

    @mcp.custom_route("/login", methods=["GET"])
    async def login(request: Request) -> HTMLResponse:
        return _auth_page(
            request,
            templates,
            "login.html",
            {"active": "account", "next": request.query_params.get("next", "/today")},
        )

    @mcp.custom_route("/login", methods=["POST"])
    async def login_post(request: Request) -> HTMLResponse | RedirectResponse:
        form = await request.form()
        next_path = _safe_next(_form_text(form, "next") or "/today")
        try:
            user = auth.authenticate_user(_form_text(form, "email"), _form_text(form, "password"))
            response = RedirectResponse(next_path, status_code=303)
            _set_session_cookie(request, response, auth.create_session(user.id), settings)
            return response
        except ValidationError:
            return _auth_page(
                request,
                templates,
                "login.html",
                {
                    "active": "account",
                    "error": "Email or password is invalid.",
                    "next": next_path,
                    "form": dict(form),
                },
            )

    @mcp.custom_route("/logout", methods=["POST"])
    async def logout(request: Request) -> RedirectResponse:
        auth.invalidate_session(request.cookies.get(SESSION_COOKIE_NAME))
        response = RedirectResponse("/login", status_code=303)
        response.delete_cookie(SESSION_COOKIE_NAME)
        return response

    @mcp.custom_route("/account", methods=["GET"])
    async def account(request: Request) -> HTMLResponse:
        return templates.TemplateResponse(
            request,
            "account.html",
            {
                "active": "account",
                "user": request.state.user,
                "settings": settings,
                "scopes": " ".join(settings.oauth_scopes),
                "clients": auth.clients_for_user(request.state.user.id),
            },
        )

    @mcp.custom_route("/account/revoke", methods=["POST"])
    async def account_revoke(request: Request) -> RedirectResponse:
        form = await request.form()
        auth.revoke_user_client(request.state.user.id, _form_text(form, "client_id"))
        return RedirectResponse("/account", status_code=303)

    @mcp.custom_route("/chatgpt/connect", methods=["GET"])
    async def chatgpt_connect(request: Request) -> HTMLResponse:
        return templates.TemplateResponse(
            request,
            "chatgpt_connect.html",
            {
                "active": "account",
                "user": request.state.user,
                "settings": settings,
                "scopes": " ".join(settings.oauth_scopes),
            },
        )

    @mcp.custom_route("/.well-known/oauth-protected-resource", methods=["GET"])
    async def protected_resource_metadata(request: Request) -> JSONResponse:
        return JSONResponse(_protected_resource_metadata(settings))

    @mcp.custom_route("/.well-known/oauth-authorization-server", methods=["GET"])
    async def authorization_server_metadata(request: Request) -> JSONResponse:
        return JSONResponse(_authorization_server_metadata(settings))

    @mcp.custom_route("/oauth/register", methods=["POST"])
    async def dynamic_client_registration(request: Request) -> JSONResponse:
        try:
            return JSONResponse(auth.register_client(await request.json()), status_code=201)
        except ValidationError as exc:
            return JSONResponse(
                {"error": "invalid_client_metadata", "error_description": str(exc)}, status_code=400
            )

    @mcp.custom_route("/oauth/authorize", methods=["GET"])
    async def authorize(request: Request) -> HTMLResponse | RedirectResponse | PlainTextResponse:
        if getattr(request.state, "user", None) is None:
            next_path = f"/oauth/authorize?{request.url.query}"
            return RedirectResponse(f"/login?next={next_path}", status_code=303)
        params = dict(request.query_params)
        try:
            data = auth.validate_authorization_request(params)
        except ValidationError as exc:
            return PlainTextResponse(str(exc), status_code=400)
        response = templates.TemplateResponse(
            request,
            "oauth_authorize.html",
            {
                "active": "account",
                "user": request.state.user,
                "client": data["client"],
                "scope": data["scope"],
                "resource": data["resource"],
                "redirect_origin": _redirect_origin(str(data["redirect_uri"])),
                "params": params,
            },
        )
        response.headers["Content-Security-Policy"] = _authorize_content_security_policy(
            str(data["redirect_uri"])
        )
        return response

    @mcp.custom_route("/oauth/authorize", methods=["POST"])
    async def authorize_post(request: Request) -> RedirectResponse | PlainTextResponse:
        form = await request.form()
        if _form_text(form, "decision") != "approve":
            return PlainTextResponse("Authorization denied.", status_code=403)
        params = {key: _form_text(form, key) for key in form if key != "decision"}
        try:
            code = auth.create_authorization_code(request.state.user.id, params)
            data = auth.validate_authorization_request(params)
        except ValidationError as exc:
            return PlainTextResponse(str(exc), status_code=400)
        return RedirectResponse(
            authorization_redirect_uri(data["redirect_uri"], code, data["state"]),
            status_code=303,
        )

    @mcp.custom_route("/oauth/token", methods=["POST"])
    async def token(request: Request) -> JSONResponse:
        form = await request.form()
        try:
            if _form_text(form, "grant_type") == "authorization_code":
                payload = auth.token_from_authorization_code(
                    code=_form_text(form, "code"),
                    client_id=_form_text(form, "client_id"),
                    redirect_uri=_form_text(form, "redirect_uri"),
                    code_verifier=_form_text(form, "code_verifier"),
                    resource=_form_text(form, "resource") or settings.resource_identifier,
                )
            elif _form_text(form, "grant_type") == "refresh_token":
                payload = auth.token_from_refresh_token(
                    refresh_token=_form_text(form, "refresh_token"),
                    client_id=_form_text(form, "client_id"),
                )
            else:
                raise AuthError("Unsupported grant type.", error="unsupported_grant_type")
        except AuthError as exc:
            return JSONResponse(
                {"error": exc.error, "error_description": str(exc)}, status_code=400
            )
        return JSONResponse(payload)

    @mcp.custom_route("/oauth/revoke", methods=["POST"])
    async def revoke(request: Request) -> JSONResponse:
        form = await request.form()
        auth.revoke_token(_form_text(form, "token"), _form_text(form, "client_id") or None)
        return JSONResponse({})


def _protected_resource_metadata(settings: Settings) -> dict[str, Any]:
    return {
        "resource": settings.resource_identifier,
        "authorization_servers": [settings.issuer_url],
        "scopes_supported": list(settings.oauth_scopes),
        "bearer_methods_supported": ["header"],
    }


def _authorization_server_metadata(settings: Settings) -> dict[str, Any]:
    issuer = settings.issuer_url
    return {
        "issuer": issuer,
        "authorization_endpoint": f"{issuer}/oauth/authorize",
        "token_endpoint": f"{issuer}/oauth/token",
        "registration_endpoint": f"{issuer}/oauth/register",
        "revocation_endpoint": f"{issuer}/oauth/revoke",
        "response_types_supported": ["code"],
        "grant_types_supported": ["authorization_code", "refresh_token"],
        "code_challenge_methods_supported": ["S256"],
        "token_endpoint_auth_methods_supported": ["none"],
        "scopes_supported": list(settings.oauth_scopes),
    }


def _authorize_content_security_policy(redirect_uri: str) -> str:
    redirect_origin = _redirect_origin(redirect_uri)
    form_action = "'self'"
    if redirect_origin:
        form_action = f"{form_action} {redirect_origin}"
    return f"default-src 'self'; base-uri 'self'; form-action {form_action}"


def _redirect_origin(redirect_uri: str) -> str:
    redirect = urlsplit(redirect_uri)
    return f"{redirect.scheme}://{redirect.netloc}" if redirect.netloc else ""


def _auth_page(
    request: Request,
    templates: Jinja2Templates,
    template_name: str,
    context: dict[str, Any],
) -> HTMLResponse:
    return templates.TemplateResponse(request, template_name, context)


def _set_session_cookie(
    request: Request,
    response: RedirectResponse,
    token: str,
    settings: Settings,
) -> None:
    response.set_cookie(
        SESSION_COOKIE_NAME,
        token,
        httponly=True,
        samesite="lax",
        secure=request.url.scheme == "https",
        max_age=settings.session_lifetime_seconds,
    )


def _safe_next(value: str) -> str:
    return value if value.startswith("/") and not value.startswith("//") else "/today"


def _form_text(form: FormData, key: str) -> str:
    value = form.get(key, "")
    return value if isinstance(value, str) else ""

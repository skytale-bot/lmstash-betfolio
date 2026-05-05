from __future__ import annotations

from pathlib import Path

from fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import FileResponse, HTMLResponse, PlainTextResponse, RedirectResponse
from starlette.templating import Jinja2Templates

from betfolio.domain import BetfolioService
from betfolio.errors import BetfolioError, NotFoundError

PACKAGE_DIR = Path(__file__).parent


def register_public_routes(
    mcp: FastMCP,
    service: BetfolioService,
    templates: Jinja2Templates,
) -> None:
    @mcp.custom_route("/profile", methods=["GET"])
    async def profile_settings(request: Request) -> HTMLResponse:
        return _profile_settings_response(request, service, templates)

    @mcp.custom_route("/profile", methods=["POST"])
    async def update_profile_settings(request: Request) -> HTMLResponse | RedirectResponse:
        form = await request.form()
        form_data = {
            "handle": str(form.get("handle", "")),
            "display_name": str(form.get("display_name", "")),
            "bio": str(form.get("bio", "")),
            "links": str(form.get("links", "")),
            "public_enabled": form.get("public_enabled") == "on",
        }
        try:
            service.update_public_profile(
                handle=str(form_data["handle"]),
                display_name=str(form_data["display_name"]),
                bio=str(form_data["bio"]),
                links=str(form_data["links"]),
                public_enabled=bool(form_data["public_enabled"]),
            )
        except BetfolioError as exc:
            profile = {
                **form_data,
                "links_text": form_data["links"],
                "public_path": f"/u/{form_data['handle']}" if form_data["handle"] else "",
            }
            return _profile_settings_response(request, service, templates, str(exc), profile)
        return RedirectResponse("/profile", status_code=303)

    @mcp.custom_route("/u/{handle}", methods=["GET"])
    async def public_profile(request: Request) -> HTMLResponse | PlainTextResponse:
        try:
            context = service.public_profile(request.path_params["handle"])
        except NotFoundError:
            return PlainTextResponse("Public profile not found.", status_code=404)
        return templates.TemplateResponse(request, "public_profile.html", context)

    @mcp.custom_route("/static/public.css", methods=["GET"])
    async def public_styles(request: Request) -> FileResponse:
        return FileResponse(PACKAGE_DIR / "static" / "public.css", media_type="text/css")


def _profile_settings_response(
    request: Request,
    service: BetfolioService,
    templates: Jinja2Templates,
    error: str | None = None,
    profile: dict[str, object] | None = None,
) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "profile_settings.html",
        {
            "profile": profile or service.public_profile_settings(),
            "active": "profile",
            "error": error or request.query_params.get("error"),
        },
    )

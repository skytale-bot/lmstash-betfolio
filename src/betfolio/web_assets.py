from __future__ import annotations

from collections.abc import Callable
from typing import Any

from fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import HTMLResponse, RedirectResponse
from starlette.templating import Jinja2Templates

from betfolio.domain import BetfolioService
from betfolio.errors import BetfolioError, ValidationError

DetailResponse = Callable[..., HTMLResponse]


def register_asset_routes(
    mcp: FastMCP,
    service: BetfolioService,
    templates: Jinja2Templates,
    detail_response: DetailResponse,
) -> None:
    @mcp.custom_route("/assets", methods=["GET"])
    async def assets(request: Request) -> HTMLResponse:
        return _assets_response(request, service, templates)

    @mcp.custom_route("/assets", methods=["POST"])
    async def create_asset_route(request: Request) -> HTMLResponse | RedirectResponse:
        form = await request.form()
        form_data = _asset_form_data(form)
        try:
            service.create_asset(**form_data)
        except BetfolioError as exc:
            return _assets_response(
                request,
                service,
                templates,
                error=str(exc),
                asset_form=form_data,
            )
        return RedirectResponse("/assets", status_code=303)

    @mcp.custom_route("/assets/{asset_slug}/edit", methods=["POST"])
    async def edit_asset_route(request: Request) -> HTMLResponse | RedirectResponse:
        asset_slug = request.path_params["asset_slug"]
        form = await request.form()
        form_data = _asset_form_data(form)
        try:
            service.edit_asset(asset_slug=asset_slug, **form_data)
        except BetfolioError as exc:
            return _assets_response(
                request,
                service,
                templates,
                error=str(exc),
                asset_form=form_data,
            )
        return RedirectResponse("/assets", status_code=303)

    @mcp.custom_route("/assets/{asset_slug}/archive", methods=["POST"])
    async def archive_asset_route(request: Request) -> RedirectResponse:
        asset_slug = request.path_params["asset_slug"]
        try:
            service.archive_asset(asset_slug)
        except BetfolioError as exc:
            return RedirectResponse(f"/assets?error={exc}", status_code=303)
        return RedirectResponse("/assets", status_code=303)

    @mcp.custom_route("/bets/{slug}/assets", methods=["POST"])
    async def create_bet_asset_route(request: Request) -> HTMLResponse | RedirectResponse:
        slug = request.path_params["slug"]
        form = await request.form()
        form_data = _asset_form_data(form)
        try:
            service.create_asset_for_bet(
                slug=slug,
                kind=form_data["kind"],
                name=form_data["name"],
                summary=form_data["summary"],
                content=form_data["content"],
                reference_url=form_data["reference_url"],
                audience_tags=form_data["audience_tags"],
                channel_tags=form_data["channel_tags"],
            )
        except ValidationError as exc:
            missing = f" Missing: {', '.join(exc.missing)}" if exc.missing else ""
            return detail_response(
                request,
                service,
                slug,
                error=f"{exc}.{missing}",
                asset_form=form_data,
            )
        except BetfolioError as exc:
            return detail_response(request, service, slug, error=str(exc), asset_form=form_data)
        return RedirectResponse(f"/bets/{slug}", status_code=303)


def _assets_response(
    request: Request,
    service: BetfolioService,
    templates: Jinja2Templates,
    error: str | None = None,
    asset_form: dict[str, Any] | None = None,
) -> HTMLResponse:
    filters = {
        "kind": request.query_params.get("kind", ""),
        "tag": request.query_params.get("tag", ""),
        "status": request.query_params.get("status", "active"),
        "source_bet": request.query_params.get("source_bet", ""),
        "source_playbook": request.query_params.get("source_playbook", ""),
    }
    return templates.TemplateResponse(
        request,
        "assets.html",
        {
            **service.asset_library(filters, include_content=True),
            "active": "assets",
            "error": error or request.query_params.get("error"),
            "asset_form": asset_form or {},
        },
    )


def _asset_form_data(form: Any) -> dict[str, Any]:
    return {
        "kind": str(form.get("kind", "")),
        "name": str(form.get("name", "")),
        "summary": str(form.get("summary", "")),
        "content": str(form.get("content", "")),
        "reference_url": str(form.get("reference_url", "")),
        "status": str(form.get("status", "active")),
        "audience_tags": str(form.get("audience_tags", "")),
        "channel_tags": str(form.get("channel_tags", "")),
        "source_bet_slug": str(form.get("source_bet_slug", "")),
        "source_playbook_slug": str(form.get("source_playbook_slug", "")),
    }

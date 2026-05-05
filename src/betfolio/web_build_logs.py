from __future__ import annotations

from collections.abc import Callable
from typing import Any

from fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import HTMLResponse, RedirectResponse

from betfolio.domain import BetfolioService
from betfolio.errors import BetfolioError, ValidationError

DetailResponse = Callable[..., HTMLResponse]


def register_build_log_routes(
    mcp: FastMCP,
    service: BetfolioService,
    detail_response: DetailResponse,
) -> None:
    @mcp.custom_route("/bets/{slug}/build-log", methods=["POST"])
    async def create_build_log_route(request: Request) -> HTMLResponse | RedirectResponse:
        slug = request.path_params["slug"]
        form = await request.form()
        form_data = _build_log_form_data(form)
        try:
            service.create_build_log_entry(slug=slug, **form_data)
        except ValidationError as exc:
            missing = f" Missing: {', '.join(exc.missing)}" if exc.missing else ""
            return detail_response(
                request,
                service,
                slug,
                error=f"{exc}.{missing}",
                build_log_form=form_data,
            )
        except BetfolioError as exc:
            return detail_response(
                request,
                service,
                slug,
                error=str(exc),
                build_log_form=form_data,
            )
        return RedirectResponse(f"/bets/{slug}", status_code=303)

    @mcp.custom_route("/bets/{slug}/build-log/{entry_id}/update", methods=["POST"])
    async def update_build_log_route(request: Request) -> HTMLResponse | RedirectResponse:
        slug = request.path_params["slug"]
        form = await request.form()
        form_data = _build_log_form_data(form)
        try:
            service.update_build_log_entry(
                slug=slug,
                entry_id=request.path_params["entry_id"],
                title=form_data["title"],
                body=form_data["body"],
            )
        except BetfolioError as exc:
            return detail_response(request, service, slug, error=str(exc))
        return RedirectResponse(f"/bets/{slug}", status_code=303)

    @mcp.custom_route("/bets/{slug}/build-log/{entry_id}/publish", methods=["POST"])
    async def publish_build_log_route(request: Request) -> RedirectResponse:
        slug = request.path_params["slug"]
        try:
            service.publish_build_log_entry(slug, request.path_params["entry_id"])
        except BetfolioError as exc:
            return RedirectResponse(f"/bets/{slug}?error={exc}", status_code=303)
        return RedirectResponse(f"/bets/{slug}", status_code=303)

    @mcp.custom_route("/bets/{slug}/build-log/{entry_id}/unpublish", methods=["POST"])
    async def unpublish_build_log_route(request: Request) -> RedirectResponse:
        slug = request.path_params["slug"]
        try:
            service.unpublish_build_log_entry(slug, request.path_params["entry_id"])
        except BetfolioError as exc:
            return RedirectResponse(f"/bets/{slug}?error={exc}", status_code=303)
        return RedirectResponse(f"/bets/{slug}", status_code=303)

    @mcp.custom_route("/bets/{slug}/build-log/source", methods=["POST"])
    async def build_log_source_route(request: Request) -> HTMLResponse | RedirectResponse:
        slug = request.path_params["slug"]
        form = await request.form()
        try:
            service.create_build_log_from_source(
                slug=slug,
                source_type=str(form.get("source_type", "")),
                source_id=str(form.get("source_id", "")),
                publish=form.get("publish") == "on",
            )
        except BetfolioError as exc:
            return detail_response(request, service, slug, error=str(exc))
        return RedirectResponse(f"/bets/{slug}", status_code=303)


def _build_log_form_data(form: Any) -> dict[str, Any]:
    return {
        "title": str(form.get("title", "")),
        "body": str(form.get("body", "")),
    }

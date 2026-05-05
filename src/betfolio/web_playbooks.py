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


def register_playbook_routes(
    mcp: FastMCP,
    service: BetfolioService,
    templates: Jinja2Templates,
    detail_response: DetailResponse,
) -> None:
    @mcp.custom_route("/playbooks", methods=["GET"])
    async def playbooks(request: Request) -> HTMLResponse:
        return templates.TemplateResponse(
            request,
            "playbooks.html",
            {
                "playbooks": service.list_playbooks(),
                "active": "playbooks",
                "error": request.query_params.get("error"),
            },
        )

    @mcp.custom_route("/playbooks", methods=["POST"])
    async def create_playbook_route(request: Request) -> HTMLResponse | RedirectResponse:
        form = await request.form()
        try:
            service.create_playbook(
                name=str(form.get("name", "")),
                summary=str(form.get("summary", "")),
                steps=str(form.get("steps", "")),
                audience_tags=str(form.get("audience_tags", "")),
                channel_tags=str(form.get("channel_tags", "")),
            )
        except BetfolioError as exc:
            return _playbooks_response(request, service, templates, error=str(exc))
        return RedirectResponse("/playbooks", status_code=303)

    @mcp.custom_route("/playbooks/{playbook_slug}/edit", methods=["POST"])
    async def edit_playbook_route(request: Request) -> HTMLResponse | RedirectResponse:
        playbook_slug = request.path_params["playbook_slug"]
        form = await request.form()
        try:
            service.edit_playbook(
                playbook_slug=playbook_slug,
                name=str(form.get("name", "")),
                summary=str(form.get("summary", "")),
                steps=str(form.get("steps", "")),
                audience_tags=str(form.get("audience_tags", "")),
                channel_tags=str(form.get("channel_tags", "")),
            )
        except BetfolioError as exc:
            return _playbooks_response(request, service, templates, error=str(exc))
        return RedirectResponse("/playbooks", status_code=303)

    @mcp.custom_route("/bets/{slug}/extract-win", methods=["POST"])
    async def extract_win_route(request: Request) -> HTMLResponse | RedirectResponse:
        slug = request.path_params["slug"]
        form = await request.form()
        form_data = _extract_form_data(form)
        try:
            service.extract_win(slug=slug, **form_data)
        except ValidationError as exc:
            missing = f" Missing: {', '.join(exc.missing)}" if exc.missing else ""
            return detail_response(
                request,
                service,
                slug,
                error=f"{exc}.{missing}",
                extract_form=form_data,
            )
        except BetfolioError as exc:
            return detail_response(request, service, slug, error=str(exc), extract_form=form_data)
        return RedirectResponse("/playbooks", status_code=303)

    @mcp.custom_route("/bets/{slug}/apply-playbook", methods=["POST"])
    async def apply_playbook_route(request: Request) -> HTMLResponse | RedirectResponse:
        slug = request.path_params["slug"]
        form = await request.form()
        form_data = {
            "playbook_slug": str(form.get("playbook_slug", "")),
            "notes": str(form.get("notes", "")),
        }
        try:
            service.apply_playbook(slug=slug, **form_data)
        except ValidationError as exc:
            missing = f" Missing: {', '.join(exc.missing)}" if exc.missing else ""
            return detail_response(
                request,
                service,
                slug,
                error=f"{exc}.{missing}",
                application_form=form_data,
            )
        except BetfolioError as exc:
            return detail_response(
                request,
                service,
                slug,
                error=str(exc),
                application_form=form_data,
            )
        return RedirectResponse(f"/bets/{slug}", status_code=303)


def _playbooks_response(
    request: Request,
    service: BetfolioService,
    templates: Jinja2Templates,
    error: str,
) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "playbooks.html",
        {"playbooks": service.list_playbooks(), "active": "playbooks", "error": error},
    )


def _extract_form_data(form: Any) -> dict[str, Any]:
    return {
        "name": str(form.get("name", "")),
        "summary": str(form.get("summary", "")),
        "steps": str(form.get("steps", "")),
        "rationale": str(form.get("rationale", "")),
        "source_exposure_id": str(form.get("source_exposure_id", "")),
        "source_signal_id": str(form.get("source_signal_id", "")),
        "audience_tags": str(form.get("audience_tags", "")),
        "channel_tags": str(form.get("channel_tags", "")),
    }

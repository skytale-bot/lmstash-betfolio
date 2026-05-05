from __future__ import annotations

from collections.abc import Callable
from typing import Any

from fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import HTMLResponse, RedirectResponse

from betfolio.domain import BetfolioService
from betfolio.errors import BetfolioError, ValidationError

DetailResponse = Callable[..., HTMLResponse]


def register_build_session_routes(
    mcp: FastMCP,
    service: BetfolioService,
    detail_response: DetailResponse,
) -> None:
    @mcp.custom_route("/bets/{slug}/build-sessions", methods=["POST"])
    async def create_build_session_route(request: Request) -> HTMLResponse | RedirectResponse:
        slug = request.path_params["slug"]
        form = await request.form()
        form_data = _build_session_form_data(form)
        try:
            service.log_build_session(slug=slug, **form_data)
        except ValidationError as exc:
            missing = f" Missing: {', '.join(exc.missing)}" if exc.missing else ""
            return detail_response(
                request,
                service,
                slug,
                error=f"{exc}.{missing}",
                build_session_form=form_data,
            )
        except BetfolioError as exc:
            return detail_response(
                request,
                service,
                slug,
                error=str(exc),
                build_session_form=form_data,
            )
        return RedirectResponse(f"/bets/{slug}", status_code=303)


def _build_session_form_data(form: Any) -> dict[str, Any]:
    return {
        "minutes": str(form.get("minutes", "")),
        "summary": str(form.get("summary", "")),
        "notes": str(form.get("notes", "")),
        "occurred_at": str(form.get("occurred_at", "")) or None,
    }

from __future__ import annotations

from fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import RedirectResponse

from betfolio.domain import BetfolioService
from betfolio.errors import BetfolioError


def register_recommendation_routes(
    mcp: FastMCP,
    service: BetfolioService,
) -> None:
    @mcp.custom_route("/recommendations/dismiss", methods=["POST"])
    async def dismiss_recommendation_route(request: Request) -> RedirectResponse:
        form = await request.form()
        return_to = _safe_return_to(str(form.get("return_to", "/today")))
        try:
            service.dismiss_recommendation_nudge(
                nudge_key=str(form.get("nudge_key", "")),
                reason=str(form.get("reason", "")),
            )
        except BetfolioError as exc:
            return RedirectResponse(f"{return_to}?error={exc}", status_code=303)
        return RedirectResponse(return_to, status_code=303)

    @mcp.custom_route("/recommendations/apply", methods=["POST"])
    async def apply_recommendation_route(request: Request) -> RedirectResponse:
        form = await request.form()
        return_to = _safe_return_to(str(form.get("return_to", "/today")))
        try:
            result = service.apply_recommendation_nudge(
                nudge_key=str(form.get("nudge_key", "")),
                notes=str(form.get("notes", "")),
            )
        except BetfolioError as exc:
            return RedirectResponse(f"{return_to}?error={exc}", status_code=303)
        return RedirectResponse(f"/bets/{result['bet']['slug']}", status_code=303)


def _safe_return_to(value: str) -> str:
    if value.startswith("/today") or value.startswith("/flywheel"):
        return value.split("?", 1)[0]
    return "/today"

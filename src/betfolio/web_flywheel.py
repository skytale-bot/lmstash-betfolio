from __future__ import annotations

from typing import Any

from fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import HTMLResponse
from starlette.templating import Jinja2Templates

from betfolio.domain import BetfolioService
from betfolio.domain_types import SIGNAL_WEIGHTS, STAGES


def register_flywheel_routes(
    mcp: FastMCP,
    service: BetfolioService,
    templates: Jinja2Templates,
) -> None:
    @mcp.custom_route("/flywheel", methods=["GET"])
    async def flywheel(request: Request) -> HTMLResponse:
        filters = _flywheel_filters_from_request(request)
        return templates.TemplateResponse(
            request,
            "flywheel.html",
            {
                "flywheel": service.flywheel(filters),
                "filters": filters,
                "tags": service.taxonomy(),
                "stages": STAGES,
                "statuses": ["active", "parked", "closed"],
                "weights": sorted(SIGNAL_WEIGHTS),
                "active": "flywheel",
                "error": request.query_params.get("error"),
            },
        )


def _flywheel_filters_from_request(request: Request) -> dict[str, Any]:
    return {
        key: request.query_params.get(key, "").strip()
        for key in ["tag", "stage", "status", "decision", "weight"]
        if request.query_params.get(key, "").strip()
    }

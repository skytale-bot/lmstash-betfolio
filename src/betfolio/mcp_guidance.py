from __future__ import annotations

from collections.abc import Callable
from typing import Any

ToolResult = Callable[[Callable[[], Any], str, str], dict[str, Any]]

GENERIC_SUCCESS_GUIDES = {
    "Define the next marketing action.",
    "Open /today and pick the next distribution action.",
}


def with_next_action(payload: dict[str, Any], next_action: str) -> dict[str, Any]:
    payload["next_action"] = validate_next_action(next_action)
    return payload


def validate_next_action(next_action: str) -> str:
    guide = next_action.strip()
    if not guide:
        raise ValueError("Tool next_action guidance is required.")
    if guide in GENERIC_SUCCESS_GUIDES:
        raise ValueError("Tool next_action guidance must be operation-specific.")
    if len(guide.split()) < 3:
        raise ValueError("Tool next_action guidance must include a concrete action.")
    if not guide.endswith((".", "?", "!")):
        raise ValueError("Tool next_action guidance must be a complete sentence.")
    return guide

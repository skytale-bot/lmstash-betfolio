from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import UTC, datetime

STAGES = [
    "problem",
    "offer",
    "price",
    "exposure",
    "tiny-build",
    "launch",
    "signal",
    "decision",
]
BUILD_FOCUSED_STAGES = {"tiny-build", "launch", "signal"}
SIGNAL_WEIGHTS = {"low", "medium", "high"}
ASSET_KINDS = {
    "code",
    "copy",
    "pricing",
    "launch",
    "template",
    "research",
    "other",
}
ASSET_STATUSES = ("active", "archived")
ASSET_LINK_TYPES = (
    "bet",
    "hypothesis",
    "playbook",
    "exposure",
    "signal",
    "decision",
    "build-log",
)
MONEY_SIGNAL_KINDS = {
    "revenue",
    "preorder",
    "paid",
    "paid-pilot",
    "subscription",
    "paid-consulting",
}
MONEY_CLOCK_FRESH_DAYS = 14
MONEY_CLOCK_COOLING_DAYS = 30
MONEY_CLOCK_LIMIT = 20
VISIBILITY_STATES = ("private", "teaser", "build-log", "public")
PUBLIC_VISIBILITY_STATES = {"teaser", "build-log", "public"}
BUILD_LOG_STATUSES = ("draft", "published", "unpublished")
BUILD_LOG_SOURCE_TYPES = ("exposure", "signal", "decision")
BUILD_RATIO_WINDOW_DAYS = 7
BUILD_RATIO_WARNING_MINUTES = 180
BUILD_RATIO_WARNING_MINUTES_PER_EXPOSURE = 180
DECISION_TYPES = {
    "kill": "closed",
    "park": "parked",
    "iterate": "active",
    "double-down": "active",
    "turn-public": "active",
    "merge-into-ecosystem": "closed",
}
HYPOTHESIS_FIELDS = {
    "audience",
    "pain",
    "price_hypothesis",
    "primary_channel",
    "next_marketing_action",
    "next_build_action",
}


@dataclass
class ValidationResult:
    ok: bool
    missing: list[str]


def now_iso() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat()


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "bet"


def public_safe_visibility(value: str | None) -> str:
    visibility = (value or "").strip()
    if visibility in VISIBILITY_STATES:
        return visibility
    return "private"


def is_public_visibility(value: str | None) -> bool:
    return public_safe_visibility(value) in PUBLIC_VISIBILITY_STATES

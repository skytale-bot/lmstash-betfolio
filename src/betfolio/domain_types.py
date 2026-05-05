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

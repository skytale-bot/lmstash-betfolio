from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any

from fastmcp import FastMCP

from betfolio.domain import BetfolioService
from betfolio.domain_types import (
    ASSET_KINDS,
    ASSET_STATUSES,
    DECISION_TYPES,
    SIGNAL_WEIGHTS,
    STAGES,
    slugify,
)
from betfolio.errors import NotFoundError, ValidationError
from betfolio.mcp_auth import MCP_READ_ANNOTATIONS, MCP_READ_META
from betfolio.mcp_guidance import with_next_action

DEFAULT_LIMIT = 20
MAX_LIMIT = 100
BET_STATUSES = {"active", "parked", "closed"}
TAG_FIELDS = ("kind", "slug", "name")
BET_FIELDS = (
    "slug",
    "name",
    "status",
    "stage",
    "audience",
    "pain",
    "price_hypothesis",
    "primary_channel",
    "next_marketing_action",
    "next_build_action",
    "next_action",
    "build_budget",
    "build_spent",
    "visibility",
    "last_exposure_at",
    "created_at",
    "updated_at",
)
HYPOTHESIS_FIELDS = (
    "version",
    "status",
    "audience",
    "pain",
    "price_hypothesis",
    "primary_channel",
    "next_marketing_action",
    "next_build_action",
    "pivot_reason",
    "outcome",
    "created_at",
    "archived_at",
)
EXPOSURE_FIELDS = ("channel", "audience", "count", "occurred_at")
SIGNAL_FIELDS = ("kind", "weight", "source", "value", "occurred_at")
DECISION_FIELDS = ("decision_type", "reason", "decided_at")
BUILD_SESSION_FIELDS = ("minutes", "summary", "occurred_at")
BUILD_RATIO_FIELDS = (
    "status",
    "recent_build_minutes",
    "recent_exposure_count",
    "minutes_per_exposure",
    "window_days",
    "rationale",
    "next_action",
)
MONEY_CLOCK_FIELDS = (
    "status",
    "days_since_signal",
    "last_money_signal_summary",
    "rationale",
    "next_action",
    "urgency",
    "thresholds",
)
BUILD_LOG_FIELDS = ("title", "status", "source_type", "published_at", "created_at", "updated_at")
ASSET_FIELDS = (
    "slug",
    "kind",
    "name",
    "summary",
    "reference_url",
    "status",
    "has_content",
    "created_at",
    "updated_at",
)
PLAYBOOK_FIELDS = (
    "slug",
    "name",
    "summary",
    "steps",
    "is_default",
    "source_rationale",
    "created_at",
    "updated_at",
)
PLAYBOOK_APPLICATION_FIELDS = ("applied_at",)
RECOMMENDATION_FIELDS = (
    "key",
    "type",
    "score",
    "rationale",
    "next_action",
    "matched_tags",
    "target",
    "source",
)
FLYWHEEL_SUMMARY_FIELDS = (
    "filters",
    "bet_count",
    "strong_signal_count",
    "failed_hypothesis_count",
    "playbook_count",
    "asset_count",
    "application_count",
    "recommendation_count",
)
TAG_CONTENT_RE = re.compile(r"[a-z0-9]", re.IGNORECASE)


def register_read_tools(mcp: FastMCP, service: BetfolioService) -> None:
    @mcp.tool(meta=MCP_READ_META, annotations=MCP_READ_ANNOTATIONS)
    def list_bets(
        status: str = "",
        stage: str = "",
        tag: str | None = None,
        limit: int | None = None,
    ) -> dict[str, Any]:
        """List portfolio bets. Use this when the user asks to see bets."""
        return _read_result(
            lambda: {
                "bets": _filtered_bets(service, status=status, stage=stage, tag=tag, limit=limit),
                "filters": _bet_filters(status=status, stage=stage, tag=tag),
            },
            "Inspect a bet with get_bet before changing evidence.",
        )

    @mcp.tool(meta=MCP_READ_META, annotations=MCP_READ_ANNOTATIONS)
    def get_bet(slug: str) -> dict[str, Any]:
        """Get one bet with current evidence and decision context."""
        return _read_result(
            lambda: _bet_context(service.bet_context(slug)),
            "Use this context to log the smallest next exposure, signal, or decision.",
            not_found_field="slug",
        )

    @mcp.tool(meta=MCP_READ_META, annotations=MCP_READ_ANNOTATIONS)
    def get_today_queue(limit: int | None = None) -> dict[str, Any]:
        """Get today's prioritized Betfolio action queue."""
        return _read_result(
            lambda: {
                "items": [_today_item(item) for item in service.today()[: _bounded_limit(limit)]]
            },
            "Start with the first queue item and log a distribution action.",
        )

    @mcp.tool(meta=MCP_READ_META, annotations=MCP_READ_ANNOTATIONS)
    def list_tags(kind: str = "") -> dict[str, Any]:
        """List reusable audience and channel taxonomy tags."""
        return _read_result(
            lambda: {"tags": _serialize_tags_payload(_tags(service, kind))},
            "Use existing tag slugs to filter bets, assets, playbooks, or flywheel learning.",
        )

    @mcp.tool(meta=MCP_READ_META, annotations=MCP_READ_ANNOTATIONS)
    def list_recommendations(
        tag: str | None = None,
        stage: str = "",
        status: str = "",
        decision: str = "",
        weight: str = "",
        limit: int | None = None,
    ) -> dict[str, Any]:
        """List reusable-learning recommendation nudges."""
        return _read_result(
            lambda: {
                "recommendations": [
                    _recommendation(recommendation)
                    for recommendation in service.recommendations(
                        _flywheel_filters(tag, stage, status, decision, weight),
                        limit=_bounded_limit(limit),
                    )
                ],
                "filters": _flywheel_filters(tag, stage, status, decision, weight),
            },
            "Apply a playbook recommendation or inspect the flywheel before changing a bet.",
        )

    @mcp.tool(meta=MCP_READ_META, annotations=MCP_READ_ANNOTATIONS)
    def get_flywheel(
        tag: str | None = None,
        stage: str = "",
        status: str = "",
        decision: str = "",
        weight: str = "",
    ) -> dict[str, Any]:
        """Get reusable portfolio learning across bets."""
        return _read_result(
            lambda: _flywheel(
                service.flywheel(_flywheel_filters(tag, stage, status, decision, weight))
            ),
            "Reuse matching playbooks or assets before creating a fresh marketing plan.",
        )

    @mcp.tool(meta=MCP_READ_META, annotations=MCP_READ_ANNOTATIONS)
    def list_playbooks(tag: str | None = None, limit: int | None = None) -> dict[str, Any]:
        """List seeded and user-created distribution playbooks."""
        return _read_result(
            lambda: {
                "playbooks": _filtered_playbooks(service, tag=tag, limit=limit),
                "filters": {"tag": _normalize_tag_filter(tag)} if tag is not None else {},
            },
            "Apply a relevant playbook to a matching active bet.",
        )

    @mcp.tool(meta=MCP_READ_META, annotations=MCP_READ_ANNOTATIONS)
    def list_assets(
        kind: str = "",
        status: str = "active",
        tag: str | None = None,
        source_bet: str = "",
        source_playbook: str = "",
        limit: int | None = None,
    ) -> dict[str, Any]:
        """List reusable portfolio assets without full asset content."""
        return _read_result(
            lambda: _asset_library(
                service,
                kind=kind,
                status=status,
                tag=tag,
                source_bet=source_bet,
                source_playbook=source_playbook,
                limit=limit,
            ),
            "Open a relevant asset with get_asset before reusing or editing it.",
        )

    @mcp.tool(meta=MCP_READ_META, annotations=MCP_READ_ANNOTATIONS)
    def get_asset(asset_slug: str) -> dict[str, Any]:
        """Get one reusable portfolio asset with full content."""
        return _read_result(
            lambda: _asset(service.get_asset(asset_slug), include_content=True),
            "Reuse this asset in the next distribution action or update it if stale.",
            not_found_field="asset_slug",
        )


def _read_result(
    operation: Callable[[], Any],
    next_action: str,
    not_found_field: str = "slug",
) -> dict[str, Any]:
    try:
        data = operation()
    except ValidationError as exc:
        return with_next_action(
            {"ok": False, "error": str(exc), "missing": exc.missing},
            "Adjust the read filters and try again.",
        )
    except NotFoundError as exc:
        return with_next_action(
            {"ok": False, "error": str(exc), "missing": [not_found_field]},
            f"Check the {not_found_field.replace('_', ' ')}.",
        )
    return with_next_action({"ok": True, "data": data}, next_action)


def _filtered_bets(
    service: BetfolioService,
    status: str,
    stage: str,
    tag: str | None,
    limit: int | None,
) -> list[dict[str, Any]]:
    filters = _bet_filters(status=status, stage=stage, tag=tag)
    bets = [_bet_summary(bet) for bet in service.list_bets()]
    if filters.get("status"):
        bets = [bet for bet in bets if bet["status"] == filters["status"]]
    if filters.get("stage"):
        bets = [bet for bet in bets if bet["stage"] == filters["stage"]]
    if filters.get("tag"):
        bets = [bet for bet in bets if _has_tag(bet, filters["tag"])]
    return bets[: _bounded_limit(limit, default=50)]


def _bet_filters(status: str, stage: str, tag: str | None) -> dict[str, str]:
    filters: dict[str, str] = {}
    status_value = status.strip()
    if status_value:
        if status_value not in BET_STATUSES:
            raise ValidationError("Bet status is invalid.", ["status"])
        filters["status"] = status_value
    stage_value = stage.strip()
    if stage_value:
        if stage_value not in STAGES:
            raise ValidationError("Bet stage is invalid.", ["stage"])
        filters["stage"] = stage_value
    tag_slug = _normalize_tag_filter(tag)
    if tag_slug:
        filters["tag"] = tag_slug
    return filters


def _bet_summary(bet: dict[str, Any]) -> dict[str, Any]:
    item = _pick(bet, BET_FIELDS)
    item["next_action"] = bet.get("next_marketing_action") or "Define the next marketing action."
    return _with_tags(item, bet)


def _tags(
    service: BetfolioService, kind: str
) -> dict[str, list[dict[str, Any]]] | list[dict[str, Any]]:
    kind_value = kind.strip()
    if not kind_value:
        return service.taxonomy()
    return service.list_tags(kind_value)


def _flywheel_filters(
    tag: str | None,
    stage: str,
    status: str,
    decision: str,
    weight: str,
) -> dict[str, str]:
    filters: dict[str, str] = {}
    tag_slug = _normalize_tag_filter(tag)
    if tag_slug:
        filters["tag"] = tag_slug
    stage_value = stage.strip()
    if stage_value:
        if stage_value not in STAGES:
            raise ValidationError("Stage filter is invalid.", ["stage"])
        filters["stage"] = stage_value
    status_value = status.strip()
    if status_value:
        if status_value not in BET_STATUSES:
            raise ValidationError("Status filter is invalid.", ["status"])
        filters["status"] = status_value
    decision_value = decision.strip()
    if decision_value:
        if decision_value not in DECISION_TYPES:
            raise ValidationError("Decision filter is invalid.", ["decision"])
        filters["decision"] = decision_value
    weight_value = weight.strip().lower()
    if weight_value:
        if weight_value not in SIGNAL_WEIGHTS:
            raise ValidationError("Signal weight filter is invalid.", ["weight"])
        filters["weight"] = weight_value
    return filters


def _filtered_playbooks(
    service: BetfolioService,
    tag: str | None,
    limit: int | None,
) -> list[dict[str, Any]]:
    playbooks = service.list_playbooks()
    tag_slug = _normalize_tag_filter(tag)
    if tag_slug:
        playbooks = [playbook for playbook in playbooks if _has_tag(playbook, tag_slug)]
    return [_playbook(playbook) for playbook in playbooks[: _bounded_limit(limit, default=50)]]


def _asset_library(
    service: BetfolioService,
    kind: str,
    status: str,
    tag: str | None,
    source_bet: str,
    source_playbook: str,
    limit: int | None,
) -> dict[str, Any]:
    filters = _asset_filters(kind, status, tag, source_bet, source_playbook)
    library = service.asset_library(filters)
    return {
        "assets": [
            _asset(asset, include_content=False)
            for asset in library["assets"][: _bounded_limit(limit)]
        ],
        "filters": library["filters"],
        "kinds": library["kinds"],
        "statuses": library["statuses"],
        "tags": _serialize_tags_payload(library["tags"]),
    }


def _asset_filters(
    kind: str,
    status: str,
    tag: str | None,
    source_bet: str,
    source_playbook: str,
) -> dict[str, str]:
    filters: dict[str, str] = {}
    kind_value = kind.strip().lower()
    if kind_value:
        if kind_value not in ASSET_KINDS:
            raise ValidationError("Asset kind is invalid.", ["kind"])
        filters["kind"] = kind_value
    status_value = status.strip()
    if status_value:
        if status_value != "all" and status_value not in ASSET_STATUSES:
            raise ValidationError("Asset status is invalid.", ["status"])
        filters["status"] = status_value
    tag_slug = _normalize_tag_filter(tag)
    if tag_slug:
        filters["tag"] = tag_slug
    if source_bet.strip():
        filters["source_bet"] = source_bet.strip()
    if source_playbook.strip():
        filters["source_playbook"] = source_playbook.strip()
    return filters


def _bounded_limit(
    limit: int | None,
    default: int = DEFAULT_LIMIT,
    maximum: int = MAX_LIMIT,
) -> int:
    if limit is None:
        return default
    try:
        value = int(limit)
    except (TypeError, ValueError) as exc:
        raise ValidationError("Limit must be a positive integer.", ["limit"]) from exc
    if value <= 0:
        raise ValidationError("Limit must be a positive integer.", ["limit"])
    return min(value, maximum)


def _has_tag(item: dict[str, Any], tag_slug: str) -> bool:
    return any(tag.get("slug") == tag_slug for tag in item.get("tags", []))


def _pick(item: dict[str, Any], fields: tuple[str, ...]) -> dict[str, Any]:
    return {field: item[field] for field in fields if field in item}


def _with_tags(item: dict[str, Any], source: dict[str, Any]) -> dict[str, Any]:
    item["tags"] = [_tag(tag) for tag in source.get("tags", [])]
    item["audience_tags"] = [_tag(tag) for tag in source.get("audience_tags", [])]
    item["channel_tags"] = [_tag(tag) for tag in source.get("channel_tags", [])]
    return item


def _normalize_tag_filter(tag: str | None) -> str:
    if tag is None:
        return ""
    raw = str(tag).strip().lstrip("#").strip()
    if not raw or TAG_CONTENT_RE.search(raw) is None:
        raise ValidationError("Tag filter is invalid.", ["tag"])
    tag_slug = slugify(raw)
    if not tag_slug:
        raise ValidationError("Tag filter is invalid.", ["tag"])
    return tag_slug


def _tag(tag: dict[str, Any]) -> dict[str, Any]:
    return _pick(tag, TAG_FIELDS)


def _hypothesis(hypothesis: dict[str, Any] | None) -> dict[str, Any] | None:
    if hypothesis is None:
        return None
    return _with_tags(_pick(hypothesis, HYPOTHESIS_FIELDS), hypothesis)


def _exposure(exposure: dict[str, Any] | None) -> dict[str, Any] | None:
    if exposure is None:
        return None
    return _with_tags(_pick(exposure, EXPOSURE_FIELDS), exposure)


def _signal(signal: dict[str, Any] | None) -> dict[str, Any] | None:
    if signal is None:
        return None
    return _with_tags(_pick(signal, SIGNAL_FIELDS), signal)


def _decision(decision: dict[str, Any]) -> dict[str, Any]:
    return _pick(decision, DECISION_FIELDS)


def _build_session(session: dict[str, Any]) -> dict[str, Any]:
    return _pick(session, BUILD_SESSION_FIELDS)


def _build_marketing_ratio(ratio: dict[str, Any]) -> dict[str, Any]:
    return _pick(ratio, BUILD_RATIO_FIELDS)


def _money_signal_clock(clock: dict[str, Any]) -> dict[str, Any]:
    return _pick(clock, MONEY_CLOCK_FIELDS)


def _build_log_entry(entry: dict[str, Any]) -> dict[str, Any]:
    return _pick(entry, BUILD_LOG_FIELDS)


def _asset(asset: dict[str, Any], include_content: bool = False) -> dict[str, Any]:
    item = _with_tags(_pick(asset, ASSET_FIELDS), asset)
    item["source"] = _source(asset.get("source", {}))
    if include_content and "content" in asset:
        item["content"] = asset["content"]
    return item


def _playbook(playbook: dict[str, Any]) -> dict[str, Any]:
    item = _with_tags(_pick(playbook, PLAYBOOK_FIELDS), playbook)
    item["source"] = _source(playbook.get("source", {}))
    if "application_count" in playbook:
        item["application_count"] = playbook["application_count"]
    return item


def _playbook_application(application: dict[str, Any]) -> dict[str, Any]:
    item = _pick(application, PLAYBOOK_APPLICATION_FIELDS)
    if "notes" in application:
        item["notes"] = application["notes"]
    if application.get("playbook") is not None:
        item["playbook"] = _playbook(application["playbook"])
    if application.get("hypothesis") is not None:
        item["hypothesis"] = _hypothesis(application["hypothesis"])
    if application.get("bet") is not None:
        item["bet"] = _bet_summary(application["bet"])
    item["tags"] = [_tag(tag) for tag in application.get("tags", [])]
    return item


def _recommendation(nudge: dict[str, Any]) -> dict[str, Any]:
    item = _pick(nudge, RECOMMENDATION_FIELDS)
    item["matched_tags"] = [_tag(tag) for tag in nudge.get("matched_tags", [])]
    item["target"] = _target(nudge.get("target", {}))
    item["source"] = _source(nudge.get("source", {}))
    return item


def _flywheel(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "summary": _pick(payload.get("summary", {}), FLYWHEEL_SUMMARY_FIELDS),
        "tag_repeats": [_tag_repeat(item) for item in payload.get("tag_repeats", [])],
        "strong_signals": [_flywheel_signal(item) for item in payload.get("strong_signals", [])],
        "failed_hypotheses": [
            _failed_hypothesis(item) for item in payload.get("failed_hypotheses", [])
        ],
        "reusable_playbooks": [
            _playbook(playbook) for playbook in payload.get("reusable_playbooks", [])
        ],
        "reusable_assets": [_asset(asset) for asset in payload.get("reusable_assets", [])],
        "applications": [
            _playbook_application(application) for application in payload.get("applications", [])
        ],
        "recommendations": [
            _recommendation(recommendation) for recommendation in payload.get("recommendations", [])
        ],
    }


def _today_item(item: dict[str, Any]) -> dict[str, Any]:
    return {
        "bet": _bet_summary(item["bet"]),
        "active_hypothesis": _hypothesis(item.get("active_hypothesis")),
        "score": item.get("score", 0),
        "reasons": list(item.get("reasons", [])),
        "last_exposure": _exposure(item.get("last_exposure")),
        "strongest_signal": _signal(item.get("strongest_signal")),
        "gate": _gate(item.get("gate", {})),
        "tags": [_tag(tag) for tag in item.get("tags", [])],
        "recommendations": [
            _recommendation(recommendation) for recommendation in item.get("recommendations", [])
        ],
        "build_marketing_ratio": _build_marketing_ratio(item.get("build_marketing_ratio", {})),
        "money_signal_clock": _money_signal_clock(item.get("money_signal_clock", {})),
        "next_action": item.get("next_action", ""),
    }


def _bet_context(context: dict[str, Any]) -> dict[str, Any]:
    return {
        "bet": _bet_summary(context["bet"]),
        "active_hypothesis": _hypothesis(context.get("active_hypothesis")),
        "hypotheses": [
            hypothesis
            for hypothesis in (_hypothesis(item) for item in context.get("hypotheses", []))
            if hypothesis is not None
        ],
        "exposures": [
            exposure
            for exposure in (_exposure(item) for item in context.get("exposures", []))
            if exposure is not None
        ],
        "signals": [
            signal
            for signal in (_signal(item) for item in context.get("signals", []))
            if signal is not None
        ],
        "decisions": [_decision(decision) for decision in context.get("decisions", [])],
        "build_sessions": [
            _build_session(session) for session in context.get("build_sessions", [])
        ],
        "build_marketing_ratio": _build_marketing_ratio(context.get("build_marketing_ratio", {})),
        "money_signal_clock": _money_signal_clock(context.get("money_signal_clock", {})),
        "build_log_entries": [
            _build_log_entry(entry) for entry in context.get("build_log_entries", [])
        ],
        "assets": [_asset(asset) for asset in context.get("assets", [])],
        "playbook_applications": [
            _playbook_application(application)
            for application in context.get("playbook_applications", [])
        ],
        "gate": _gate(context.get("gate", {})),
        "tags": [_tag(tag) for tag in context.get("tags", [])],
    }


def _serialize_tags_payload(
    payload: dict[str, list[dict[str, Any]]] | list[dict[str, Any]],
) -> dict[str, list[dict[str, Any]]] | list[dict[str, Any]]:
    if isinstance(payload, list):
        return [_tag(tag) for tag in payload]
    return {kind: [_tag(tag) for tag in tags] for kind, tags in payload.items()}


def _source(source: dict[str, Any]) -> dict[str, Any]:
    item: dict[str, Any] = {}
    if "application_count" in source:
        item["application_count"] = source["application_count"]
    if "pivot_reason" in source:
        item["pivot_reason"] = source["pivot_reason"]
    if "outcome" in source:
        item["outcome"] = source["outcome"]
    for key in ("bet", "hypothesis", "playbook", "exposure", "signal", "decision", "build-log"):
        if isinstance(source.get(key), list):
            item[key] = [_source_item(key, value) for value in source[key]]
        elif isinstance(source.get(key), dict):
            item[key] = _source_item(key, source[key])
    return item


def _source_item(key: str, value: dict[str, Any]) -> dict[str, Any]:
    if key == "bet":
        return _bet_summary(value)
    if key == "hypothesis":
        return _hypothesis(value) or {}
    if key == "playbook":
        return _playbook(value)
    if key == "exposure":
        return _exposure(value) or {}
    if key == "signal":
        return _signal(value) or {}
    if key == "decision":
        return _decision(value)
    if key == "build-log":
        return _build_log_entry(value)
    return {}


def _target(target: dict[str, Any]) -> dict[str, Any]:
    item: dict[str, Any] = {}
    if target.get("bet") is not None:
        item["bet"] = _bet_summary(target["bet"])
    if target.get("hypothesis") is not None:
        item["hypothesis"] = _hypothesis(target["hypothesis"])
    return item


def _gate(gate: dict[str, Any]) -> dict[str, Any]:
    return {"ok": bool(gate.get("ok", False)), "missing": list(gate.get("missing", []))}


def _tag_repeat(item: dict[str, Any]) -> dict[str, Any]:
    return {
        "tag": _tag(item.get("tag", {})),
        "count": item.get("count", 0),
        "bets": [_bet_summary(bet) for bet in item.get("bets", [])],
        "playbooks": [_playbook(playbook) for playbook in item.get("playbooks", [])],
        "assets": [_asset(asset) for asset in item.get("assets", [])],
    }


def _flywheel_signal(item: dict[str, Any]) -> dict[str, Any]:
    signal = _signal(item)
    if signal is None:
        signal = {}
    signal["bet"] = _bet_summary(item["bet"])
    signal["hypothesis"] = _hypothesis(item.get("hypothesis"))
    return signal


def _failed_hypothesis(item: dict[str, Any]) -> dict[str, Any]:
    return {
        "bet": _bet_summary(item["bet"]),
        "hypothesis": _hypothesis(item.get("hypothesis")),
        "pivot_reason": item.get("pivot_reason", ""),
        "outcome": item.get("outcome", ""),
        "archived_at": item.get("archived_at"),
        "tags": [_tag(tag) for tag in item.get("tags", [])],
    }

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from betfolio.db import Database, row_to_dict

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


@dataclass
class ValidationResult:
    ok: bool
    missing: list[str]


class BetfolioError(Exception):
    pass


class NotFoundError(BetfolioError):
    pass


class ValidationError(BetfolioError):
    def __init__(self, message: str, missing: list[str] | None = None) -> None:
        super().__init__(message)
        self.missing = missing or []


def now_iso() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat()


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "bet"


class BetfolioService:
    def __init__(self, db: Database) -> None:
        self.db = db

    def create_bet(self, name: str, slug: str | None = None, **fields: Any) -> dict[str, Any]:
        name = name.strip()
        if not name:
            raise ValidationError("Bet name is required.", ["name"])
        slug_value = slugify(slug or name)
        values = self._bet_field_values(fields)
        with self.db.connect() as conn:
            try:
                conn.execute(
                    """
                    INSERT INTO bets (
                        slug, name, audience, pain, price_hypothesis, primary_channel,
                        next_marketing_action, next_build_action, build_budget,
                        build_spent, visibility, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        slug_value,
                        name,
                        values["audience"],
                        values["pain"],
                        values["price_hypothesis"],
                        values["primary_channel"],
                        values["next_marketing_action"],
                        values["next_build_action"],
                        values["build_budget"],
                        values["build_spent"],
                        values["visibility"],
                        now_iso(),
                    ),
                )
            except Exception as exc:
                if "UNIQUE" in str(exc).upper():
                    raise ValidationError("Bet slug already exists.", ["slug"]) from exc
                raise
        return self.get_bet(slug_value)

    def update_bet(self, slug: str, **fields: Any) -> dict[str, Any]:
        allowed = {
            "name",
            "audience",
            "pain",
            "price_hypothesis",
            "primary_channel",
            "next_marketing_action",
            "next_build_action",
            "build_budget",
            "build_spent",
            "visibility",
        }
        updates = {key: value for key, value in fields.items() if key in allowed}
        if not updates:
            return self.get_bet(slug)
        assignments = ", ".join(f"{key} = ?" for key in updates)
        values = [self._normalize_field(key, value) for key, value in updates.items()]
        values.extend([now_iso(), slug])
        with self.db.connect() as conn:
            cursor = conn.execute(
                f"UPDATE bets SET {assignments}, updated_at = ? WHERE slug = ?",
                values,
            )
            if cursor.rowcount == 0:
                raise NotFoundError(f"Bet not found: {slug}")
        return self.get_bet(slug)

    def advance_stage(self, slug: str, stage: str) -> dict[str, Any]:
        if stage not in STAGES:
            raise ValidationError("Unknown stage.", ["stage"])
        bet = self.get_bet(slug)
        gate = self.stage_gate_status(bet, stage)
        if not gate.ok:
            raise ValidationError("Stage gate requirements missing.", gate.missing)
        with self.db.connect() as conn:
            conn.execute(
                "UPDATE bets SET stage = ?, updated_at = ? WHERE slug = ?",
                (stage, now_iso(), slug),
            )
        return self.get_bet(slug)

    def log_exposure(
        self,
        slug: str,
        channel: str,
        audience: str = "",
        reference: str = "",
        notes: str = "",
        count: int = 1,
        occurred_at: str | None = None,
    ) -> dict[str, Any]:
        bet = self.get_bet(slug)
        if not channel.strip():
            raise ValidationError("Exposure channel is required.", ["channel"])
        occurred = occurred_at or now_iso()
        with self.db.connect() as conn:
            conn.execute(
                """
                INSERT INTO exposures (
                    bet_id, channel, audience, reference, notes, count, occurred_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    bet["id"],
                    channel.strip(),
                    audience.strip(),
                    reference.strip(),
                    notes.strip(),
                    count,
                    occurred,
                ),
            )
            conn.execute(
                "UPDATE bets SET last_exposure_at = ?, updated_at = ? WHERE id = ?",
                (occurred, now_iso(), bet["id"]),
            )
        return {"bet": self.get_bet(slug), "exposure": self.list_exposures(slug, limit=1)[0]}

    def record_signal(
        self,
        slug: str,
        kind: str,
        source: str = "",
        notes: str = "",
        value: str = "",
        weight: str | None = None,
        occurred_at: str | None = None,
    ) -> dict[str, Any]:
        bet = self.get_bet(slug)
        kind_value = kind.strip().lower()
        if not kind_value:
            raise ValidationError("Signal kind is required.", ["kind"])
        weight_value = weight or (
            "high" if kind_value in {"revenue", "preorder", "paid"} else "medium"
        )
        if weight_value not in SIGNAL_WEIGHTS:
            raise ValidationError("Signal weight must be low, medium, or high.", ["weight"])
        with self.db.connect() as conn:
            conn.execute(
                """
                INSERT INTO signals (bet_id, kind, weight, source, notes, value, occurred_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    bet["id"],
                    kind_value,
                    weight_value,
                    source.strip(),
                    notes.strip(),
                    value.strip(),
                    occurred_at or now_iso(),
                ),
            )
        return {"bet": self.get_bet(slug), "signal": self.list_signals(slug, limit=1)[0]}

    def decide_bet(self, slug: str, decision_type: str, reason: str) -> dict[str, Any]:
        bet = self.get_bet(slug)
        if decision_type not in DECISION_TYPES:
            raise ValidationError("Unknown decision type.", ["decision_type"])
        if not reason.strip():
            raise ValidationError("Decision reason is required.", ["reason"])
        with self.db.connect() as conn:
            conn.execute(
                """
                INSERT INTO decisions (bet_id, decision_type, reason, decided_at)
                VALUES (?, ?, ?, ?)
                """,
                (bet["id"], decision_type, reason.strip(), now_iso()),
            )
            conn.execute(
                "UPDATE bets SET status = ?, stage = 'decision', updated_at = ? WHERE id = ?",
                (DECISION_TYPES[decision_type], now_iso(), bet["id"]),
            )
        return {"bet": self.get_bet(slug), "decision": self.list_decisions(slug, limit=1)[0]}

    def get_bet(self, slug: str) -> dict[str, Any]:
        with self.db.connect() as conn:
            row = conn.execute("SELECT * FROM bets WHERE slug = ?", (slug,)).fetchone()
        bet = row_to_dict(row)
        if bet is None:
            raise NotFoundError(f"Bet not found: {slug}")
        return bet

    def list_bets(self) -> list[dict[str, Any]]:
        with self.db.connect() as conn:
            rows = conn.execute("SELECT * FROM bets ORDER BY created_at DESC, id DESC").fetchall()
        return [dict(row) for row in rows]

    def list_exposures(self, slug: str, limit: int = 20) -> list[dict[str, Any]]:
        bet = self.get_bet(slug)
        with self.db.connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM exposures
                WHERE bet_id = ?
                ORDER BY occurred_at DESC, id DESC
                LIMIT ?
                """,
                (bet["id"], limit),
            ).fetchall()
        return [dict(row) for row in rows]

    def list_signals(self, slug: str, limit: int = 20) -> list[dict[str, Any]]:
        bet = self.get_bet(slug)
        with self.db.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM signals WHERE bet_id = ? ORDER BY occurred_at DESC, id DESC LIMIT ?",
                (bet["id"], limit),
            ).fetchall()
        return [dict(row) for row in rows]

    def list_decisions(self, slug: str, limit: int = 20) -> list[dict[str, Any]]:
        bet = self.get_bet(slug)
        with self.db.connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM decisions
                WHERE bet_id = ?
                ORDER BY decided_at DESC, id DESC
                LIMIT ?
                """,
                (bet["id"], limit),
            ).fetchall()
        return [dict(row) for row in rows]

    def list_playbooks(self) -> list[dict[str, Any]]:
        with self.db.connect() as conn:
            rows = conn.execute("SELECT * FROM playbooks ORDER BY is_default DESC, name").fetchall()
        playbooks = []
        for row in rows:
            item = dict(row)
            item["channel_tags"] = json.loads(item["channel_tags"])
            item["audience_tags"] = json.loads(item["audience_tags"])
            item["steps"] = json.loads(item["steps"])
            playbooks.append(item)
        return playbooks

    def stage_gate_status(
        self,
        bet: dict[str, Any],
        target_stage: str | None = None,
    ) -> ValidationResult:
        stage = target_stage or bet["stage"]
        missing: list[str] = []
        if stage in {"offer", "price", "exposure"} | BUILD_FOCUSED_STAGES:
            missing.extend(self._missing_fields(bet, ["audience", "pain"]))
        if stage in {"price", "exposure"} | BUILD_FOCUSED_STAGES:
            missing.extend(self._missing_fields(bet, ["price_hypothesis", "primary_channel"]))
        if stage in {"exposure"} | BUILD_FOCUSED_STAGES and not self._has_exposure(bet["id"]):
            missing.append("exposure evidence")
        if stage in BUILD_FOCUSED_STAGES:
            missing.extend(self._missing_fields(bet, ["next_marketing_action"]))
            if bet["build_budget"] in {None, ""}:
                missing.append("build_budget")
        return ValidationResult(ok=not missing, missing=missing)

    def today(self) -> list[dict[str, Any]]:
        items = []
        for bet in self.list_bets():
            if bet["status"] not in {"active", "parked"}:
                continue
            exposures = self.list_exposures(bet["slug"], limit=1)
            signals = self.list_signals(bet["slug"], limit=1)
            decisions = self.list_decisions(bet["slug"], limit=1)
            gate = self.stage_gate_status(bet, "tiny-build")
            reasons = []
            score = 0
            if not exposures:
                reasons.append("No exposure logged")
                score += 50
            if not bet["next_marketing_action"]:
                reasons.append("Missing next marketing action")
                score += 30
            if bet["price_hypothesis"] and not signals:
                reasons.append("No signal against price")
                score += 20
            if (
                bet["build_budget"] is not None
                and bet["build_spent"] > bet["build_budget"]
                and not signals
            ):
                reasons.append("Build budget exceeded without signal")
                score += 60
            if bet["stage"] == "signal" and not decisions:
                reasons.append("Decision due")
                score += 40
            if not gate.ok and bet["stage"] in BUILD_FOCUSED_STAGES:
                reasons.append("Build stage has missing gate evidence")
                score += 35
            items.append(
                {
                    "bet": bet,
                    "score": score,
                    "reasons": reasons or ["Keep momentum"],
                    "last_exposure": exposures[0] if exposures else None,
                    "strongest_signal": self._strongest_signal(bet["slug"]),
                    "gate": {"ok": gate.ok, "missing": gate.missing},
                    "next_action": (
                        bet["next_marketing_action"] or "Define the next marketing action"
                    ),
                }
            )
        return sorted(items, key=lambda item: item["score"], reverse=True)

    def bet_context(self, slug: str) -> dict[str, Any]:
        bet = self.get_bet(slug)
        gate = self.stage_gate_status(bet, "tiny-build")
        return {
            "bet": bet,
            "exposures": self.list_exposures(slug, limit=5),
            "signals": self.list_signals(slug, limit=5),
            "decisions": self.list_decisions(slug, limit=5),
            "gate": {"ok": gate.ok, "missing": gate.missing},
        }

    def _bet_field_values(self, fields: dict[str, Any]) -> dict[str, Any]:
        defaults = {
            "audience": "",
            "pain": "",
            "price_hypothesis": "",
            "primary_channel": "",
            "next_marketing_action": "",
            "next_build_action": "",
            "build_budget": None,
            "build_spent": 0,
            "visibility": "private",
        }
        return {
            key: self._normalize_field(key, fields.get(key, default))
            for key, default in defaults.items()
        }

    def _normalize_field(self, key: str, value: Any) -> Any:
        if key in {"build_budget", "build_spent"}:
            if value in {None, ""}:
                return None if key == "build_budget" else 0
            return int(value)
        if value is None:
            return ""
        return str(value).strip()

    def _missing_fields(self, bet: dict[str, Any], fields: list[str]) -> list[str]:
        return [field for field in fields if not bet.get(field)]

    def _has_exposure(self, bet_id: int) -> bool:
        with self.db.connect() as conn:
            row = conn.execute(
                "SELECT 1 FROM exposures WHERE bet_id = ? LIMIT 1",
                (bet_id,),
            ).fetchone()
        return row is not None

    def _strongest_signal(self, slug: str) -> dict[str, Any] | None:
        weights = {"high": 3, "medium": 2, "low": 1}
        signals = self.list_signals(slug, limit=20)
        if not signals:
            return None
        return sorted(signals, key=lambda signal: weights[signal["weight"]], reverse=True)[0]

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from betfolio.db import Database, row_to_dict
from betfolio.errors import BetfolioError, NotFoundError, ValidationError
from betfolio.taxonomy import TaxonomyMixin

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


class BetfolioService(TaxonomyMixin):
    def __init__(self, db: Database) -> None:
        self.db = db

    def create_bet(self, name: str, slug: str | None = None, **fields: Any) -> dict[str, Any]:
        name = name.strip()
        if not name:
            raise ValidationError("Bet name is required.", ["name"])
        slug_value = slugify(slug or name)
        values = self._bet_field_values(fields)
        tag_inputs = self._tag_inputs_from_fields(fields)
        with self.db.connect() as conn:
            try:
                cursor = conn.execute(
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
                bet_id = cursor.lastrowid
                if bet_id is None:
                    raise BetfolioError("Failed to create bet.")
                hypothesis_id = self._create_hypothesis(conn, bet_id, 1, values)
                self._replace_hypothesis_tag_inputs(conn, hypothesis_id, tag_inputs)
            except Exception as exc:
                if "UNIQUE" in str(exc).upper():
                    raise ValidationError("Bet slug already exists.", ["slug"]) from exc
                raise
        return self.get_bet(slug_value)

    def update_bet(self, slug: str, **fields: Any) -> dict[str, Any]:
        tag_inputs = self._tag_inputs_from_fields(fields)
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
        if not updates and not tag_inputs:
            return self.get_bet(slug)
        with self.db.connect() as conn:
            bet = self.get_bet(slug)
            if updates:
                assignments = ", ".join(f"{key} = ?" for key in updates)
                values = [self._normalize_field(key, value) for key, value in updates.items()]
                values.extend([now_iso(), slug])
                cursor = conn.execute(
                    f"UPDATE bets SET {assignments}, updated_at = ? WHERE slug = ?",
                    values,
                )
                if cursor.rowcount == 0:
                    raise NotFoundError(f"Bet not found: {slug}")
                hypothesis_updates = {
                    key: self._normalize_field(key, value)
                    for key, value in updates.items()
                    if key in HYPOTHESIS_FIELDS
                }
                if hypothesis_updates:
                    self._update_active_hypothesis_for_slug(conn, slug, hypothesis_updates)
            elif bet is None:
                raise NotFoundError(f"Bet not found: {slug}")
            if tag_inputs:
                active = row_to_dict(self._active_hypothesis_row(conn, bet["id"]))
                if active is None:
                    raise NotFoundError(f"Active hypothesis not found for bet: {slug}")
                self._replace_hypothesis_tag_inputs(conn, active["id"], tag_inputs)
        return self.get_bet(slug)

    def get_active_hypothesis(self, slug: str) -> dict[str, Any]:
        bet = self.get_bet(slug)
        with self.db.connect() as conn:
            row = self._active_hypothesis_row(conn, bet["id"])
        hypothesis = row_to_dict(row)
        if hypothesis is None:
            raise NotFoundError(f"Active hypothesis not found for bet: {slug}")
        with self.db.connect() as conn:
            return self._decorate_hypothesis(conn, hypothesis)

    def list_hypotheses(self, slug: str, limit: int = 20) -> list[dict[str, Any]]:
        bet = self.get_bet(slug)
        with self.db.connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM hypotheses
                WHERE bet_id = ?
                ORDER BY version DESC
                LIMIT ?
                """,
                (bet["id"], limit),
            ).fetchall()
            return [self._decorate_hypothesis(conn, dict(row)) for row in rows]

    def pivot_bet(
        self,
        slug: str,
        pivot_reason: str,
        outcome: str = "",
        **fields: Any,
    ) -> dict[str, Any]:
        reason = pivot_reason.strip()
        if not reason:
            raise ValidationError("Pivot reason is required.", ["pivot_reason"])

        tag_inputs = self._tag_inputs_from_fields(fields)
        normalized_fields = {
            key: self._normalize_field(key, value)
            for key, value in fields.items()
            if key in HYPOTHESIS_FIELDS and value not in {None, ""}
        }
        if not normalized_fields and not self._tag_inputs_have_values(tag_inputs):
            raise ValidationError("New hypothesis evidence is required.", ["hypothesis evidence"])

        bet = self.get_bet(slug)
        with self.db.connect() as conn:
            active = row_to_dict(self._active_hypothesis_row(conn, bet["id"]))
            if active is None:
                raise NotFoundError(f"Active hypothesis not found for bet: {slug}")
            active_with_tags = self._decorate_hypothesis(conn, active)
            next_version = int(active["version"]) + 1
            next_values = {
                field: normalized_fields.get(field, active[field]) for field in HYPOTHESIS_FIELDS
            }
            conn.execute(
                """
                UPDATE hypotheses
                SET status = 'archived', pivot_reason = ?, outcome = ?, archived_at = ?
                WHERE id = ?
                """,
                (reason, outcome.strip(), now_iso(), active["id"]),
            )
            new_hypothesis_id = self._create_hypothesis(
                conn,
                bet["id"],
                next_version,
                next_values,
            )
            self._copy_subject_tags(
                conn,
                "hypothesis_tags",
                "hypothesis_id",
                active["id"],
                new_hypothesis_id,
            )
            self._replace_hypothesis_tag_inputs(conn, new_hypothesis_id, tag_inputs)
            self._sync_bet_snapshot(conn, bet["id"], next_values)
            hypothesis_row = row_to_dict(
                conn.execute(
                    "SELECT * FROM hypotheses WHERE id = ?",
                    (new_hypothesis_id,),
                ).fetchone()
            )
            if hypothesis_row is None:
                raise BetfolioError("Failed to create pivot hypothesis.")
            hypothesis = self._decorate_hypothesis(conn, hypothesis_row)

        return {
            "bet": self.get_bet(slug),
            "active_hypothesis": hypothesis,
            "archived_hypothesis": {
                **active_with_tags,
                "status": "archived",
                "pivot_reason": reason,
                "outcome": outcome.strip(),
            },
        }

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
        audience_tags: Any = None,
        channel_tags: Any = None,
    ) -> dict[str, Any]:
        bet = self.get_bet(slug)
        hypothesis = self.get_active_hypothesis(slug)
        if not channel.strip():
            raise ValidationError("Exposure channel is required.", ["channel"])
        occurred = occurred_at or now_iso()
        with self.db.connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO exposures (
                    bet_id, hypothesis_id, channel, audience, reference, notes, count,
                    occurred_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    bet["id"],
                    hypothesis["id"],
                    channel.strip(),
                    audience.strip(),
                    reference.strip(),
                    notes.strip(),
                    count,
                    occurred,
                ),
            )
            exposure_id = cursor.lastrowid
            if exposure_id is None:
                raise BetfolioError("Failed to log exposure.")
            self._attach_tag_inputs(
                conn,
                "exposure_tags",
                "exposure_id",
                int(exposure_id),
                {"audience": audience_tags, "channel": channel_tags},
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
        audience_tags: Any = None,
        channel_tags: Any = None,
    ) -> dict[str, Any]:
        bet = self.get_bet(slug)
        hypothesis = self.get_active_hypothesis(slug)
        kind_value = kind.strip().lower()
        if not kind_value:
            raise ValidationError("Signal kind is required.", ["kind"])
        weight_value = weight or (
            "high" if kind_value in {"revenue", "preorder", "paid"} else "medium"
        )
        if weight_value not in SIGNAL_WEIGHTS:
            raise ValidationError("Signal weight must be low, medium, or high.", ["weight"])
        with self.db.connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO signals (
                    bet_id, hypothesis_id, kind, weight, source, notes, value, occurred_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    bet["id"],
                    hypothesis["id"],
                    kind_value,
                    weight_value,
                    source.strip(),
                    notes.strip(),
                    value.strip(),
                    occurred_at or now_iso(),
                ),
            )
            signal_id = cursor.lastrowid
            if signal_id is None:
                raise BetfolioError("Failed to record signal.")
            self._attach_tag_inputs(
                conn,
                "signal_tags",
                "signal_id",
                int(signal_id),
                {"audience": audience_tags, "channel": channel_tags},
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
            bets = []
            for row in rows:
                bet = dict(row)
                active = row_to_dict(self._active_hypothesis_row(conn, bet["id"]))
                tags = []
                if active is not None:
                    tags = self._tags_for_subject(
                        conn,
                        "hypothesis_tags",
                        "hypothesis_id",
                        active["id"],
                    )
                bet["tags"] = tags
                bet["audience_tags"] = self._tags_by_kind(tags, "audience")
                bet["channel_tags"] = self._tags_by_kind(tags, "channel")
                bets.append(bet)
            return bets

    def list_exposures(
        self,
        slug: str,
        limit: int = 20,
        active_only: bool = True,
    ) -> list[dict[str, Any]]:
        bet = self.get_bet(slug)
        hypothesis = self.get_active_hypothesis(slug) if active_only else None
        where = "bet_id = ?"
        params: list[Any] = [bet["id"]]
        if hypothesis is not None:
            where += " AND hypothesis_id = ?"
            params.append(hypothesis["id"])
        params.append(limit)
        with self.db.connect() as conn:
            rows = conn.execute(
                f"""
                SELECT * FROM exposures
                WHERE {where}
                ORDER BY occurred_at DESC, id DESC
                LIMIT ?
                """,
                params,
            ).fetchall()
            return [
                self._decorate_subject(conn, dict(row), "exposure_tags", "exposure_id")
                for row in rows
            ]

    def list_signals(
        self,
        slug: str,
        limit: int = 20,
        active_only: bool = True,
    ) -> list[dict[str, Any]]:
        bet = self.get_bet(slug)
        hypothesis = self.get_active_hypothesis(slug) if active_only else None
        where = "bet_id = ?"
        params: list[Any] = [bet["id"]]
        if hypothesis is not None:
            where += " AND hypothesis_id = ?"
            params.append(hypothesis["id"])
        params.append(limit)
        with self.db.connect() as conn:
            rows = conn.execute(
                f"""
                SELECT * FROM signals
                WHERE {where}
                ORDER BY occurred_at DESC, id DESC
                LIMIT ?
                """,
                params,
            ).fetchall()
            return [
                self._decorate_subject(conn, dict(row), "signal_tags", "signal_id") for row in rows
            ]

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
                legacy_channel_tags = json.loads(item["channel_tags"])
                legacy_audience_tags = json.loads(item["audience_tags"])
                item = self._decorate_subject(conn, item, "playbook_tags", "playbook_id")
                item["steps"] = json.loads(item["steps"])
                item["legacy_channel_tags"] = legacy_channel_tags
                item["legacy_audience_tags"] = legacy_audience_tags
                playbooks.append(item)
            return playbooks

    def stage_gate_status(
        self,
        bet: dict[str, Any],
        target_stage: str | None = None,
    ) -> ValidationResult:
        stage = target_stage or bet["stage"]
        missing: list[str] = []
        hypothesis = self.get_active_hypothesis(bet["slug"])
        if stage in {"offer", "price", "exposure"} | BUILD_FOCUSED_STAGES:
            missing.extend(self._missing_fields(hypothesis, ["audience", "pain"]))
        if stage in {"price", "exposure"} | BUILD_FOCUSED_STAGES:
            missing.extend(
                self._missing_fields(hypothesis, ["price_hypothesis", "primary_channel"])
            )
        if stage in {"exposure"} | BUILD_FOCUSED_STAGES and not self._has_exposure(
            hypothesis["id"]
        ):
            missing.append("exposure evidence")
        if stage in BUILD_FOCUSED_STAGES:
            missing.extend(self._missing_fields(hypothesis, ["next_marketing_action"]))
            if bet["build_budget"] in {None, ""}:
                missing.append("build_budget")
        return ValidationResult(ok=not missing, missing=missing)

    def today(self) -> list[dict[str, Any]]:
        items = []
        for bet in self.list_bets():
            if bet["status"] not in {"active", "parked"}:
                continue
            hypothesis = self.get_active_hypothesis(bet["slug"])
            exposures = self.list_exposures(bet["slug"], limit=1)
            signals = self.list_signals(bet["slug"], limit=1)
            decisions = self.list_decisions(bet["slug"], limit=1)
            gate = self.stage_gate_status(bet, "tiny-build")
            reasons = []
            score = 0
            if not exposures:
                reasons.append("No exposure logged")
                score += 50
            if not hypothesis["next_marketing_action"]:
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
                    "active_hypothesis": hypothesis,
                    "score": score,
                    "reasons": reasons or ["Keep momentum"],
                    "last_exposure": exposures[0] if exposures else None,
                    "strongest_signal": self._strongest_signal(bet["slug"]),
                    "gate": {"ok": gate.ok, "missing": gate.missing},
                    "tags": hypothesis["tags"],
                    "next_action": (
                        hypothesis["next_marketing_action"] or "Define the next marketing action"
                    ),
                }
            )
        return sorted(items, key=lambda item: item["score"], reverse=True)

    def bet_context(self, slug: str) -> dict[str, Any]:
        bet = self.get_bet(slug)
        hypothesis = self.get_active_hypothesis(slug)
        gate = self.stage_gate_status(bet, "tiny-build")
        return {
            "bet": bet,
            "active_hypothesis": hypothesis,
            "hypotheses": self.list_hypotheses(slug, limit=10),
            "exposures": self.list_exposures(slug, limit=5),
            "signals": self.list_signals(slug, limit=5),
            "decisions": self.list_decisions(slug, limit=5),
            "gate": {"ok": gate.ok, "missing": gate.missing},
            "tags": hypothesis["tags"],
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

    def _active_hypothesis_row(self, conn: Any, bet_id: int) -> Any:
        return conn.execute(
            """
            SELECT * FROM hypotheses
            WHERE bet_id = ? AND status = 'active'
            ORDER BY version DESC
            LIMIT 1
            """,
            (bet_id,),
        ).fetchone()

    def _create_hypothesis(
        self,
        conn: Any,
        bet_id: int,
        version: int,
        values: dict[str, Any],
    ) -> int:
        cursor = conn.execute(
            """
            INSERT INTO hypotheses (
                bet_id, version, status, audience, pain, price_hypothesis,
                primary_channel, next_marketing_action, next_build_action
            )
            VALUES (?, ?, 'active', ?, ?, ?, ?, ?, ?)
            """,
            (
                bet_id,
                version,
                values.get("audience", ""),
                values.get("pain", ""),
                values.get("price_hypothesis", ""),
                values.get("primary_channel", ""),
                values.get("next_marketing_action", ""),
                values.get("next_build_action", ""),
            ),
        )
        return int(cursor.lastrowid)

    def _update_active_hypothesis_for_slug(
        self,
        conn: Any,
        slug: str,
        updates: dict[str, Any],
    ) -> None:
        if not updates:
            return
        assignments = ", ".join(f"{key} = ?" for key in updates)
        values = list(updates.values())
        values.append(slug)
        conn.execute(
            f"""
            UPDATE hypotheses
            SET {assignments}
            WHERE id = (
                SELECT hypotheses.id
                FROM hypotheses
                JOIN bets ON bets.id = hypotheses.bet_id
                WHERE bets.slug = ? AND hypotheses.status = 'active'
                ORDER BY hypotheses.version DESC
                LIMIT 1
            )
            """,
            values,
        )

    def _sync_bet_snapshot(self, conn: Any, bet_id: int, values: dict[str, Any]) -> None:
        conn.execute(
            """
            UPDATE bets
            SET audience = ?,
                pain = ?,
                price_hypothesis = ?,
                primary_channel = ?,
                next_marketing_action = ?,
                next_build_action = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                values.get("audience", ""),
                values.get("pain", ""),
                values.get("price_hypothesis", ""),
                values.get("primary_channel", ""),
                values.get("next_marketing_action", ""),
                values.get("next_build_action", ""),
                now_iso(),
                bet_id,
            ),
        )

    def _has_exposure(self, hypothesis_id: int) -> bool:
        with self.db.connect() as conn:
            row = conn.execute(
                "SELECT 1 FROM exposures WHERE hypothesis_id = ? LIMIT 1",
                (hypothesis_id,),
            ).fetchone()
        return row is not None

    def _strongest_signal(self, slug: str) -> dict[str, Any] | None:
        weights = {"high": 3, "medium": 2, "low": 1}
        signals = self.list_signals(slug, limit=20)
        if not signals:
            return None
        return sorted(signals, key=lambda signal: weights[signal["weight"]], reverse=True)[0]

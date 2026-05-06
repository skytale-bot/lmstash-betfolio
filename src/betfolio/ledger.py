# mypy: disable-error-code=attr-defined
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from betfolio.domain_types import (
    DECISION_TYPES,
    MONEY_SIGNAL_KINDS,
    SIGNAL_WEIGHTS,
    STAGES,
    now_iso,
)
from betfolio.errors import BetfolioError, ValidationError

if TYPE_CHECKING:
    from betfolio.db import Database as DatabaseType


class LedgerMixin:
    if TYPE_CHECKING:
        db: DatabaseType

    def advance_stage(self, slug: str, stage: str) -> dict[str, Any]:
        if stage not in STAGES:
            raise ValidationError("Unknown stage.", ["stage"])
        bet = self.get_bet(slug)
        gate = self.stage_gate_status(bet, stage)
        if not gate.ok:
            raise ValidationError("Stage gate requirements missing.", gate.missing)
        with self.db.connect() as conn:
            conn.execute(
                "UPDATE bets SET stage = ?, updated_at = ? WHERE slug = ? AND user_id = ?",
                (stage, now_iso(), slug, self._required_user_id()),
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
                    user_id, bet_id, hypothesis_id, channel, audience, reference, notes, count,
                    occurred_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    self._required_user_id(),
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
        weight_value = weight or ("high" if kind_value in MONEY_SIGNAL_KINDS else "medium")
        if weight_value not in SIGNAL_WEIGHTS:
            raise ValidationError("Signal weight must be low, medium, or high.", ["weight"])
        with self.db.connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO signals (
                    user_id, bet_id, hypothesis_id, kind, weight, source, notes, value, occurred_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    self._required_user_id(),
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
                INSERT INTO decisions (user_id, bet_id, decision_type, reason, decided_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (self._required_user_id(), bet["id"], decision_type, reason.strip(), now_iso()),
            )
            conn.execute(
                "UPDATE bets SET status = ?, stage = 'decision', updated_at = ? WHERE id = ?",
                (DECISION_TYPES[decision_type], now_iso(), bet["id"]),
            )
        return {"bet": self.get_bet(slug), "decision": self.list_decisions(slug, limit=1)[0]}

    def list_exposures(
        self,
        slug: str,
        limit: int = 20,
        active_only: bool = True,
    ) -> list[dict[str, Any]]:
        bet = self.get_bet(slug)
        hypothesis = self.get_active_hypothesis(slug) if active_only else None
        where = "bet_id = ? AND user_id = ?"
        params: list[Any] = [bet["id"], self._required_user_id()]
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
        where = "bet_id = ? AND user_id = ?"
        params: list[Any] = [bet["id"], self._required_user_id()]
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
                WHERE bet_id = ? AND user_id = ?
                ORDER BY decided_at DESC, id DESC
                LIMIT ?
                """,
                (bet["id"], self._required_user_id(), limit),
            ).fetchall()
        return [dict(row) for row in rows]

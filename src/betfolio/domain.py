from __future__ import annotations

from typing import Any

from betfolio.assets import AssetMixin
from betfolio.auth import current_user_id
from betfolio.build_logs import BuildLogMixin
from betfolio.build_sessions import BuildSessionMixin
from betfolio.db import Database, row_to_dict
from betfolio.domain_types import HYPOTHESIS_FIELDS, VISIBILITY_STATES, now_iso, slugify
from betfolio.errors import BetfolioError, NotFoundError, ValidationError
from betfolio.hypotheses import HypothesisMixin
from betfolio.ledger import LedgerMixin
from betfolio.money_clocks import MoneySignalClockMixin
from betfolio.playbooks import PlaybookMixin
from betfolio.public_profiles import PublicProfileMixin
from betfolio.recommendations import RecommendationsMixin
from betfolio.reporting import ReportingMixin
from betfolio.taxonomy import TaxonomyMixin


class BetfolioService(
    HypothesisMixin,
    TaxonomyMixin,
    LedgerMixin,
    AssetMixin,
    BuildLogMixin,
    BuildSessionMixin,
    MoneySignalClockMixin,
    PlaybookMixin,
    RecommendationsMixin,
    PublicProfileMixin,
    ReportingMixin,
):
    def __init__(self, db: Database, user_id: int | None = None) -> None:
        self.db = db
        self.user_id = user_id

    def with_user(self, user_id: int | None) -> BetfolioService:
        return type(self)(self.db, user_id)

    def _required_user_id(self) -> int:
        user_id = current_user_id() or self.user_id
        if user_id is None:
            with self.db.connect() as conn:
                rows = conn.execute("SELECT id FROM users LIMIT 2").fetchall()
            if len(rows) == 1:
                return int(rows[0]["id"])
            raise ValidationError("Authentication is required.", ["user"])
        return user_id

    def create_bet(self, name: str, slug: str | None = None, **fields: Any) -> dict[str, Any]:
        name = name.strip()
        if not name:
            raise ValidationError("Bet name is required.", ["name"])
        slug_value = slugify(slug or name)
        values = self._bet_field_values(fields)
        tag_inputs = self._tag_inputs_from_fields(fields)
        user_id = self._required_user_id()
        with self.db.connect() as conn:
            try:
                cursor = conn.execute(
                    """
                    INSERT INTO bets (
                        user_id, slug, name, audience, pain, price_hypothesis, primary_channel,
                        next_marketing_action, next_build_action, build_budget,
                        build_spent, visibility, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        user_id,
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
                    f"""
                    UPDATE bets
                    SET {assignments}, updated_at = ?
                    WHERE slug = ? AND user_id = ?
                    """,
                    [*values, self._required_user_id()],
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

    def get_bet(self, slug: str) -> dict[str, Any]:
        user_id = self._required_user_id()
        with self.db.connect() as conn:
            row = conn.execute(
                "SELECT * FROM bets WHERE slug = ? AND user_id = ?",
                (slug, user_id),
            ).fetchone()
        bet = row_to_dict(row)
        if bet is None:
            raise NotFoundError(f"Bet not found: {slug}")
        return bet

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
        if key == "visibility":
            visibility = "private" if value in {None, ""} else str(value).strip()
            if visibility not in VISIBILITY_STATES:
                raise ValidationError("Bet visibility is invalid.", ["visibility"])
            return visibility
        if value is None:
            return ""
        return str(value).strip()

    def _missing_fields(self, bet: dict[str, Any], fields: list[str]) -> list[str]:
        return [field for field in fields if not bet.get(field)]

    def _active_hypothesis_row(self, conn: Any, bet_id: int) -> Any:
        return conn.execute(
            """
            SELECT * FROM hypotheses
            WHERE bet_id = ? AND user_id = ? AND status = 'active'
            ORDER BY version DESC
            LIMIT 1
            """,
            (bet_id, self._required_user_id()),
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
                user_id, bet_id, version, status, audience, pain, price_hypothesis,
                primary_channel, next_marketing_action, next_build_action
            )
            VALUES (?, ?, ?, 'active', ?, ?, ?, ?, ?, ?)
            """,
            (
                self._required_user_id(),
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
                WHERE bets.slug = ?
                  AND bets.user_id = ?
                  AND hypotheses.user_id = ?
                  AND hypotheses.status = 'active'
                ORDER BY hypotheses.version DESC
                LIMIT 1
            )
            """,
            [*values, self._required_user_id(), self._required_user_id()],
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
              AND user_id = ?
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
                self._required_user_id(),
            ),
        )

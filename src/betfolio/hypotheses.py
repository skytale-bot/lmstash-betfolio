# mypy: disable-error-code=attr-defined
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from betfolio.db import row_to_dict
from betfolio.domain_types import HYPOTHESIS_FIELDS, now_iso
from betfolio.errors import BetfolioError, NotFoundError, ValidationError

if TYPE_CHECKING:
    from betfolio.db import Database as DatabaseType


class HypothesisMixin:
    if TYPE_CHECKING:
        db: DatabaseType

    def get_bet(self, slug: str) -> dict[str, Any]:
        raise NotImplementedError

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
                WHERE bet_id = ? AND user_id = ?
                ORDER BY version DESC
                LIMIT ?
                """,
                (bet["id"], self._required_user_id(), limit),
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
                WHERE id = ? AND user_id = ?
                """,
                (reason, outcome.strip(), now_iso(), active["id"], self._required_user_id()),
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

# mypy: disable-error-code=attr-defined
from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

from betfolio.db import row_to_dict
from betfolio.domain_types import now_iso, slugify
from betfolio.errors import BetfolioError, NotFoundError, ValidationError

if TYPE_CHECKING:
    from betfolio.db import Database as DatabaseType


class PlaybookMixin:
    if TYPE_CHECKING:
        db: DatabaseType

    def create_playbook(
        self,
        name: str,
        summary: str = "",
        steps: Any = None,
        audience_tags: Any = None,
        channel_tags: Any = None,
        source_bet_id: int | None = None,
        source_hypothesis_id: int | None = None,
        source_exposure_id: int | None = None,
        source_signal_id: int | None = None,
        source_rationale: str = "",
    ) -> dict[str, Any]:
        name_value = name.strip()
        step_values = self._step_values(steps)
        if not name_value:
            raise ValidationError("Playbook name is required.", ["name"])
        if not step_values:
            raise ValidationError("At least one playbook step is required.", ["steps"])
        with self.db.connect() as conn:
            try:
                cursor = conn.execute(
                    """
                    INSERT INTO playbooks (
                        user_id, slug, name, summary, steps, is_default, source_bet_id,
                        source_hypothesis_id, source_exposure_id, source_signal_id,
                        source_rationale, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, 0, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        self._required_user_id(),
                        self._unique_playbook_slug(conn, name_value),
                        name_value,
                        summary.strip(),
                        json.dumps(step_values),
                        source_bet_id,
                        source_hypothesis_id,
                        source_exposure_id,
                        source_signal_id,
                        source_rationale.strip(),
                        now_iso(),
                    ),
                )
            except Exception as exc:
                if "UNIQUE" in str(exc).upper():
                    raise ValidationError("Playbook name already exists.", ["name"]) from exc
                raise
            playbook_id = cursor.lastrowid
            if playbook_id is None:
                raise BetfolioError("Failed to create playbook.")
            self._replace_playbook_tag_inputs(
                conn,
                int(playbook_id),
                {"audience": audience_tags, "channel": channel_tags},
            )
            return self._playbook_by_id(conn, int(playbook_id))

    def edit_playbook(
        self,
        playbook_slug: str,
        name: str,
        summary: str = "",
        steps: Any = None,
        audience_tags: Any = None,
        channel_tags: Any = None,
    ) -> dict[str, Any]:
        step_values = self._step_values(steps)
        if not name.strip():
            raise ValidationError("Playbook name is required.", ["name"])
        if not step_values:
            raise ValidationError("At least one playbook step is required.", ["steps"])
        with self.db.connect() as conn:
            row = self._playbook_row(conn, playbook_slug)
            if row is None:
                raise NotFoundError(f"Playbook not found: {playbook_slug}")
            if row["is_default"]:
                raise ValidationError("Default playbooks cannot be edited.", ["playbook"])
            conn.execute(
                """
                UPDATE playbooks
                SET name = ?, summary = ?, steps = ?, updated_at = ?
                WHERE id = ? AND user_id = ?
                """,
                (
                    name.strip(),
                    summary.strip(),
                    json.dumps(step_values),
                    now_iso(),
                    row["id"],
                    self._required_user_id(),
                ),
            )
            self._replace_playbook_tag_inputs(
                conn,
                int(row["id"]),
                {"audience": audience_tags, "channel": channel_tags},
            )
            return self._playbook_by_id(conn, int(row["id"]))

    def extract_win(
        self,
        slug: str,
        name: str,
        steps: Any,
        rationale: str,
        summary: str = "",
        source_exposure_id: int | str | None = None,
        source_signal_id: int | str | None = None,
        audience_tags: Any = None,
        channel_tags: Any = None,
    ) -> dict[str, Any]:
        rationale_value = rationale.strip()
        if not rationale_value:
            raise ValidationError("Extraction rationale is required.", ["rationale"])
        bet = self.get_bet(slug)
        hypothesis = self.get_active_hypothesis(slug)
        exposure_id = self._validate_source_evidence(
            "exposures",
            bet["id"],
            source_exposure_id,
            "source_exposure_id",
        )
        signal_id = self._validate_source_evidence(
            "signals",
            bet["id"],
            source_signal_id,
            "source_signal_id",
        )
        playbook = self.create_playbook(
            name=name,
            summary=summary,
            steps=steps,
            audience_tags=(
                audience_tags
                if audience_tags is not None
                else [tag["name"] for tag in hypothesis["audience_tags"]]
            ),
            channel_tags=(
                channel_tags
                if channel_tags is not None
                else [tag["name"] for tag in hypothesis["channel_tags"]]
            ),
            source_bet_id=bet["id"],
            source_hypothesis_id=hypothesis["id"],
            source_exposure_id=exposure_id,
            source_signal_id=signal_id,
            source_rationale=rationale_value,
        )
        return {"bet": self.get_bet(slug), "playbook": playbook}

    def apply_playbook(self, slug: str, playbook_slug: str, notes: str) -> dict[str, Any]:
        note_value = notes.strip()
        if not playbook_slug.strip():
            raise ValidationError("Playbook is required.", ["playbook"])
        if not note_value:
            raise ValidationError("Application notes are required.", ["notes"])
        bet = self.get_bet(slug)
        hypothesis = self.get_active_hypothesis(slug)
        with self.db.connect() as conn:
            playbook_row = self._playbook_row(conn, playbook_slug)
            if playbook_row is None:
                raise NotFoundError(f"Playbook not found: {playbook_slug}")
            cursor = conn.execute(
                """
                INSERT INTO playbook_applications (
                    user_id, playbook_id, bet_id, hypothesis_id, notes
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    self._required_user_id(),
                    playbook_row["id"],
                    bet["id"],
                    hypothesis["id"],
                    note_value,
                ),
            )
            application_id = cursor.lastrowid
            if application_id is None:
                raise BetfolioError("Failed to apply playbook.")
            application = self._playbook_application_by_id(conn, int(application_id))
        return {"bet": self.get_bet(slug), "application": application}

    def list_playbooks(self) -> list[dict[str, Any]]:
        with self.db.connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM playbooks
                WHERE user_id = ? OR user_id IS NULL
                ORDER BY is_default DESC, name
                """,
                (self._required_user_id(),),
            ).fetchall()
            return [self._public_playbook(conn, dict(row)) for row in rows]

    def list_playbook_applications(self, slug: str) -> list[dict[str, Any]]:
        bet = self.get_bet(slug)
        with self.db.connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM playbook_applications
                WHERE bet_id = ? AND user_id = ?
                ORDER BY applied_at DESC, id DESC
                """,
                (bet["id"], self._required_user_id()),
            ).fetchall()
            return [self._public_playbook_application(conn, dict(row)) for row in rows]

    def _step_values(self, steps: Any) -> list[str]:
        if steps is None:
            return []
        if isinstance(steps, str):
            raw_steps = steps.splitlines()
        elif isinstance(steps, list | tuple):
            raw_steps = list(steps)
        else:
            raw_steps = [str(steps)]
        return [str(step).strip() for step in raw_steps if str(step).strip()]

    def _validate_source_evidence(
        self,
        table: str,
        bet_id: int,
        source_id: int | str | None,
        field: str,
    ) -> int | None:
        if source_id in {None, ""}:
            return None
        try:
            evidence_id = int(str(source_id))
        except ValueError as exc:
            raise ValidationError("Source evidence must be a numeric id.", [field]) from exc
        with self.db.connect() as conn:
            row = conn.execute(
                f"SELECT id FROM {table} WHERE id = ? AND bet_id = ? AND user_id = ?",
                (evidence_id, bet_id, self._required_user_id()),
            ).fetchone()
        if row is None:
            raise ValidationError("Source evidence was not found.", [field])
        return evidence_id

    def _playbook_row(self, conn: Any, playbook_slug: str) -> Any:
        return conn.execute(
            """
            SELECT * FROM playbooks
            WHERE (slug = ? OR name = ?)
              AND (user_id = ? OR user_id IS NULL)
            """,
            (playbook_slug, playbook_slug, self._required_user_id()),
        ).fetchone()

    def _playbook_by_id(self, conn: Any, playbook_id: int) -> dict[str, Any]:
        row = row_to_dict(
            conn.execute(
                "SELECT * FROM playbooks WHERE id = ? AND (user_id = ? OR user_id IS NULL)",
                (playbook_id, self._required_user_id()),
            ).fetchone()
        )
        if row is None:
            raise BetfolioError("Failed to load playbook.")
        return self._public_playbook(conn, row)

    def _playbook_application_by_id(self, conn: Any, application_id: int) -> dict[str, Any]:
        row = row_to_dict(
            conn.execute(
                "SELECT * FROM playbook_applications WHERE id = ? AND user_id = ?",
                (application_id, self._required_user_id()),
            ).fetchone()
        )
        if row is None:
            raise BetfolioError("Failed to load playbook application.")
        return self._public_playbook_application(conn, row)

    def _unique_playbook_slug(self, conn: Any, name: str) -> str:
        base_slug = slugify(name)
        slug = base_slug
        suffix = 2
        while conn.execute("SELECT 1 FROM playbooks WHERE slug = ?", (slug,)).fetchone():
            slug = f"{base_slug}-{suffix}"
            suffix += 1
        return slug

    def _replace_playbook_tag_inputs(
        self,
        conn: Any,
        playbook_id: int,
        tag_inputs: dict[str, Any],
    ) -> None:
        for kind, labels in tag_inputs.items():
            if labels is not None:
                self._replace_subject_tags(
                    conn,
                    "playbook_tags",
                    "playbook_id",
                    playbook_id,
                    kind,
                    labels,
                )

    def _public_playbook(self, conn: Any, playbook: dict[str, Any]) -> dict[str, Any]:
        item = self._decorate_subject(conn, playbook, "playbook_tags", "playbook_id")
        source = self._playbook_source(conn, item)
        return {
            "slug": item["slug"],
            "name": item["name"],
            "summary": item["summary"],
            "steps": json.loads(item["steps"]),
            "is_default": bool(item["is_default"]),
            "tags": item["tags"],
            "audience_tags": item["audience_tags"],
            "channel_tags": item["channel_tags"],
            "source": source,
            "source_rationale": item["source_rationale"],
            "created_at": item["created_at"],
            "updated_at": item["updated_at"],
        }

    def _playbook_source(self, conn: Any, playbook: dict[str, Any]) -> dict[str, Any]:
        source: dict[str, Any] = {}
        if playbook.get("source_bet_id"):
            bet = row_to_dict(
                conn.execute(
                    "SELECT slug, name, stage, status FROM bets WHERE id = ? AND user_id = ?",
                    (playbook["source_bet_id"], self._required_user_id()),
                ).fetchone()
            )
            if bet is not None:
                source["bet"] = bet
        if playbook.get("source_hypothesis_id"):
            hypothesis = row_to_dict(
                conn.execute(
                    """
                    SELECT version, status, audience, primary_channel, price_hypothesis
                    FROM hypotheses
                    WHERE id = ? AND user_id = ?
                    """,
                    (playbook["source_hypothesis_id"], self._required_user_id()),
                ).fetchone()
            )
            if hypothesis is not None:
                source["hypothesis"] = hypothesis
        if playbook.get("source_exposure_id"):
            exposure = row_to_dict(
                conn.execute(
                    """
                    SELECT channel, audience, reference, count, occurred_at
                    FROM exposures
                    WHERE id = ? AND user_id = ?
                    """,
                    (playbook["source_exposure_id"], self._required_user_id()),
                ).fetchone()
            )
            if exposure is not None:
                source["exposure"] = exposure
        if playbook.get("source_signal_id"):
            signal = row_to_dict(
                conn.execute(
                    """
                    SELECT kind, weight, source, value, occurred_at
                    FROM signals
                    WHERE id = ? AND user_id = ?
                    """,
                    (playbook["source_signal_id"], self._required_user_id()),
                ).fetchone()
            )
            if signal is not None:
                source["signal"] = signal
        return source

    def _public_playbook_application(
        self,
        conn: Any,
        application: dict[str, Any],
    ) -> dict[str, Any]:
        playbook = self._playbook_by_id(conn, application["playbook_id"])
        hypothesis = row_to_dict(
            conn.execute(
                "SELECT version, status FROM hypotheses WHERE id = ? AND user_id = ?",
                (application["hypothesis_id"], self._required_user_id()),
            ).fetchone()
        )
        return {
            "playbook": playbook,
            "notes": application["notes"],
            "applied_at": application["applied_at"],
            "hypothesis": hypothesis,
        }

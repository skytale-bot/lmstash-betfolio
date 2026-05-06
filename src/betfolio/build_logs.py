# mypy: disable-error-code=attr-defined
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from betfolio.db import row_to_dict
from betfolio.domain_types import BUILD_LOG_SOURCE_TYPES, BUILD_LOG_STATUSES, now_iso
from betfolio.errors import BetfolioError, NotFoundError, ValidationError

if TYPE_CHECKING:
    from betfolio.db import Database as DatabaseType


class BuildLogMixin:
    if TYPE_CHECKING:
        db: DatabaseType

    def create_build_log_entry(
        self,
        slug: str,
        title: str,
        body: str,
        status: str = "draft",
        source_type: str | None = None,
        source_id: int | str | None = None,
    ) -> dict[str, Any]:
        bet = self.get_bet(slug)
        title_value, body_value = self._build_log_content(title, body)
        status_value = self._build_log_status(status)
        source_type_value, source_id_value = self._build_log_source(source_type, source_id)
        published_at = now_iso() if status_value == "published" else None
        with self.db.connect() as conn:
            hypothesis = row_to_dict(self._active_hypothesis_row(conn, bet["id"]))
            if hypothesis is None:
                raise NotFoundError(f"Active hypothesis not found for bet: {slug}")
            self._validate_build_log_source(conn, bet["id"], source_type_value, source_id_value)
            cursor = conn.execute(
                """
                INSERT INTO build_log_entries (
                    user_id, bet_id, hypothesis_id, source_type, source_id, title, body,
                    status, created_at, updated_at, published_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    self._required_user_id(),
                    bet["id"],
                    hypothesis["id"],
                    source_type_value,
                    source_id_value,
                    title_value,
                    body_value,
                    status_value,
                    now_iso(),
                    now_iso(),
                    published_at,
                ),
            )
            entry_id = cursor.lastrowid
            if entry_id is None:
                raise BetfolioError("Failed to create build-log entry.")
        return self.get_build_log_entry(slug, int(entry_id))

    def create_build_log_from_source(
        self,
        slug: str,
        source_type: str,
        source_id: int | str,
        publish: bool = False,
    ) -> dict[str, Any]:
        title, body = self.build_log_source_draft(slug, source_type, source_id)
        return self.create_build_log_entry(
            slug=slug,
            title=title,
            body=body,
            status="published" if publish else "draft",
            source_type=source_type,
            source_id=source_id,
        )

    def build_log_source_draft(
        self,
        slug: str,
        source_type: str,
        source_id: int | str,
    ) -> tuple[str, str]:
        bet = self.get_bet(slug)
        source_type_value, source_id_value = self._build_log_source(source_type, source_id)
        if source_type_value is None or source_id_value is None:
            raise ValidationError("Build-log source is required.", ["source_type", "source_id"])
        with self.db.connect() as conn:
            source = self._validate_build_log_source(
                conn,
                bet["id"],
                source_type_value,
                source_id_value,
            )
        return self._build_log_source_summary(source_type_value, source)

    def update_build_log_entry(
        self,
        slug: str,
        entry_id: int | str,
        title: str,
        body: str,
    ) -> dict[str, Any]:
        bet = self.get_bet(slug)
        title_value, body_value = self._build_log_content(title, body)
        with self.db.connect() as conn:
            cursor = conn.execute(
                """
                UPDATE build_log_entries
                SET title = ?, body = ?, updated_at = ?
                WHERE id = ? AND bet_id = ? AND user_id = ?
                """,
                (
                    title_value,
                    body_value,
                    now_iso(),
                    self._entry_id(entry_id),
                    bet["id"],
                    self._required_user_id(),
                ),
            )
            if cursor.rowcount == 0:
                raise NotFoundError("Build-log entry not found.")
        return self.get_build_log_entry(slug, entry_id)

    def publish_build_log_entry(self, slug: str, entry_id: int | str) -> dict[str, Any]:
        return self._set_build_log_status(slug, entry_id, "published")

    def unpublish_build_log_entry(self, slug: str, entry_id: int | str) -> dict[str, Any]:
        return self._set_build_log_status(slug, entry_id, "unpublished")

    def get_build_log_entry(self, slug: str, entry_id: int | str) -> dict[str, Any]:
        bet = self.get_bet(slug)
        with self.db.connect() as conn:
            row = conn.execute(
                """
                SELECT * FROM build_log_entries
                WHERE id = ? AND bet_id = ? AND user_id = ?
                """,
                (self._entry_id(entry_id), bet["id"], self._required_user_id()),
            ).fetchone()
        entry = row_to_dict(row)
        if entry is None:
            raise NotFoundError("Build-log entry not found.")
        return entry

    def list_build_log_entries(self, slug: str, limit: int = 20) -> list[dict[str, Any]]:
        bet = self.get_bet(slug)
        with self.db.connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM build_log_entries
                WHERE bet_id = ? AND user_id = ?
                ORDER BY updated_at DESC, created_at DESC, id DESC
                LIMIT ?
                """,
                (bet["id"], self._required_user_id(), limit),
            ).fetchall()
        return [dict(row) for row in rows]

    def public_build_log_entries_for_bet(
        self,
        bet_id: int,
        limit: int = 3,
    ) -> list[dict[str, Any]]:
        with self.db.connect() as conn:
            return self._public_build_log_entries_for_bet(conn, bet_id, limit)

    def _public_build_log_entries_for_bet(
        self,
        conn: Any,
        bet_id: int,
        limit: int = 3,
    ) -> list[dict[str, Any]]:
        rows = conn.execute(
            """
            SELECT id, bet_id, hypothesis_id, source_type, title, body, published_at
            FROM build_log_entries
            WHERE bet_id = ? AND status = 'published'
            ORDER BY published_at DESC, id DESC
            LIMIT ?
            """,
            (bet_id, limit),
        ).fetchall()
        return [dict(row) for row in rows]

    def _set_build_log_status(
        self,
        slug: str,
        entry_id: int | str,
        status: str,
    ) -> dict[str, Any]:
        bet = self.get_bet(slug)
        status_value = self._build_log_status(status)
        published_at = now_iso() if status_value == "published" else None
        with self.db.connect() as conn:
            cursor = conn.execute(
                """
                UPDATE build_log_entries
                SET status = ?, updated_at = ?, published_at = ?
                WHERE id = ? AND bet_id = ? AND user_id = ?
                """,
                (
                    status_value,
                    now_iso(),
                    published_at,
                    self._entry_id(entry_id),
                    bet["id"],
                    self._required_user_id(),
                ),
            )
            if cursor.rowcount == 0:
                raise NotFoundError("Build-log entry not found.")
        return self.get_build_log_entry(slug, entry_id)

    def _build_log_content(self, title: str, body: str) -> tuple[str, str]:
        title_value = title.strip()
        body_value = body.strip()
        missing = []
        if not title_value:
            missing.append("title")
        if not body_value:
            missing.append("body")
        if missing:
            raise ValidationError("Build-log entry needs title and body.", missing)
        return title_value, body_value

    def _build_log_status(self, value: str | None) -> str:
        status = (value or "draft").strip()
        if status not in BUILD_LOG_STATUSES:
            raise ValidationError("Build-log status is invalid.", ["status"])
        return status

    def _build_log_source(
        self,
        source_type: str | None,
        source_id: int | str | None,
    ) -> tuple[str | None, int | None]:
        source_type_value = (source_type or "").strip() or None
        source_id_text = "" if source_id is None else str(source_id).strip()
        if source_type_value is None and not source_id_text:
            return None, None
        if source_type_value not in BUILD_LOG_SOURCE_TYPES:
            raise ValidationError("Build-log source type is invalid.", ["source_type"])
        if not source_id_text:
            raise ValidationError("Build-log source id is required.", ["source_id"])
        try:
            source_id_value = int(source_id_text)
        except ValueError as exc:
            raise ValidationError("Build-log source id is invalid.", ["source_id"]) from exc
        if source_id_value <= 0:
            raise ValidationError("Build-log source id is invalid.", ["source_id"])
        return source_type_value, source_id_value

    def _validate_build_log_source(
        self,
        conn: Any,
        bet_id: int,
        source_type: str | None,
        source_id: int | None,
    ) -> dict[str, Any] | None:
        if source_type is None and source_id is None:
            return None
        if source_type is None or source_id is None:
            raise ValidationError("Build-log source is incomplete.", ["source_type", "source_id"])
        table = {
            "exposure": "exposures",
            "signal": "signals",
            "decision": "decisions",
        }[source_type]
        row = conn.execute(
            f"SELECT * FROM {table} WHERE id = ? AND user_id = ?",
            (source_id, self._required_user_id()),
        ).fetchone()
        source = row_to_dict(row)
        if source is None or source["bet_id"] != bet_id:
            raise ValidationError("Build-log source does not belong to this bet.", ["source_id"])
        return source

    def _build_log_source_summary(
        self,
        source_type: str,
        source: dict[str, Any] | None,
    ) -> tuple[str, str]:
        if source is None:
            raise ValidationError("Build-log source is required.", ["source_id"])
        if source_type == "exposure":
            channel = source["channel"]
            count = int(source["count"] or 1)
            noun = "person" if count == 1 else "people"
            return (
                f"Shared {channel} exposure",
                f"Reached {count} {noun} through {channel}.",
            )
        if source_type == "signal":
            value = f" with value {source['value']}" if source.get("value") else ""
            return (
                f"Shared {source['kind']} signal",
                f"Recorded a {source['weight']}-weight {source['kind']} signal{value}.",
            )
        return (
            f"Shared {source['decision_type']} decision",
            f"Recorded a {source['decision_type']} decision for this bet.",
        )

    def _entry_id(self, value: int | str) -> int:
        try:
            entry_id = int(str(value).strip())
        except ValueError as exc:
            raise ValidationError("Build-log entry id is invalid.", ["entry_id"]) from exc
        if entry_id <= 0:
            raise ValidationError("Build-log entry id is invalid.", ["entry_id"])
        return entry_id

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

from betfolio.db import row_to_dict
from betfolio.errors import BetfolioError, NotFoundError, ValidationError

if TYPE_CHECKING:
    from betfolio.db import Database as DatabaseType

TAG_KINDS = {"audience", "channel"}
TAG_INPUT_FIELDS = {
    "audience_tags": "audience",
    "channel_tags": "channel",
}


class TaxonomyMixin:
    if TYPE_CHECKING:
        db: DatabaseType

    def get_bet(self, slug: str) -> dict[str, Any]:
        raise NotImplementedError

    def get_active_hypothesis(self, slug: str) -> dict[str, Any]:
        raise NotImplementedError

    def _active_hypothesis_row(self, conn: Any, bet_id: int) -> Any:
        raise NotImplementedError

    def _required_user_id(self) -> int:
        raise NotImplementedError

    def create_tag(self, kind: str, name: str) -> dict[str, Any]:
        with self.db.connect() as conn:
            tag_id = self._upsert_tag(conn, kind, name)
            row = conn.execute("SELECT * FROM tags WHERE id = ?", (tag_id,)).fetchone()
        if row is None:
            raise BetfolioError("Failed to create tag.")
        return self._public_tag(row)

    def list_tags(self, kind: str | None = None) -> list[dict[str, Any]]:
        with self.db.connect() as conn:
            return self._list_tags(conn, kind)

    def taxonomy(self) -> dict[str, list[dict[str, Any]]]:
        return {kind: self.list_tags(kind) for kind in sorted(TAG_KINDS)}

    def set_hypothesis_tags(
        self,
        slug: str,
        audience_tags: Any = None,
        channel_tags: Any = None,
    ) -> dict[str, Any]:
        bet = self.get_bet(slug)
        with self.db.connect() as conn:
            active = row_to_dict(self._active_hypothesis_row(conn, bet["id"]))
            if active is None:
                raise NotFoundError(f"Active hypothesis not found for bet: {slug}")
            tag_inputs = {
                kind: labels
                for kind, labels in {
                    "audience": audience_tags,
                    "channel": channel_tags,
                }.items()
                if labels is not None
            }
            self._replace_hypothesis_tag_inputs(conn, active["id"], tag_inputs)
        active_hypothesis = self.get_active_hypothesis(slug)
        return {
            "bet": self.get_bet(slug),
            "active_hypothesis": active_hypothesis,
            "tags": active_hypothesis["tags"],
        }

    def _tag_inputs_from_fields(self, fields: dict[str, Any]) -> dict[str, Any]:
        return {kind: fields[field] for field, kind in TAG_INPUT_FIELDS.items() if field in fields}

    def _tag_inputs_have_values(self, tag_inputs: dict[str, Any]) -> bool:
        return any(self._tag_labels(labels) for labels in tag_inputs.values())

    def _tag_labels(self, value: Any) -> list[str]:
        if value is None:
            return []
        if isinstance(value, str):
            raw_labels = re.split(r"[,\n]+", value)
        elif isinstance(value, list | tuple | set):
            raw_labels = []
            for item in value:
                raw_labels.extend(self._tag_labels(item))
        else:
            raw_labels = [str(value)]
        labels = []
        seen = set()
        for raw_label in raw_labels:
            label = str(raw_label).strip().lstrip("#").strip()
            if not label:
                continue
            slug = _slugify(label)
            if slug in seen:
                continue
            labels.append(label)
            seen.add(slug)
        return labels

    def _validate_tag_kind(self, kind: str | None) -> str:
        if kind not in TAG_KINDS:
            raise ValidationError("Tag kind must be audience or channel.", ["tag_kind"])
        return kind

    def _upsert_tag(self, conn: Any, kind: str, label: str) -> int:
        kind_value = self._validate_tag_kind(kind)
        labels = self._tag_labels(label)
        if not labels:
            raise ValidationError("Tag name is required.", ["tag"])
        name = labels[0]
        slug = _slugify(name)
        conn.execute(
            """
            INSERT OR IGNORE INTO tags (user_id, kind, slug, name)
            VALUES (?, ?, ?, ?)
            """,
            (None, kind_value, slug, name),
        )
        row = conn.execute(
            """
            SELECT id FROM tags
            WHERE kind = ? AND slug = ? AND user_id IS NULL
            LIMIT 1
            """,
            (kind_value, slug),
        ).fetchone()
        if row is None:
            raise BetfolioError("Failed to create tag.")
        return int(row["id"])

    def _list_tags(self, conn: Any, kind: str | None = None) -> list[dict[str, Any]]:
        params: list[Any] = [self._required_user_id()]
        where = "WHERE (user_id = ? OR user_id IS NULL)"
        if kind is not None:
            where += " AND kind = ?"
            params.append(self._validate_tag_kind(kind))
        rows = conn.execute(
            f"""
            SELECT kind, slug, name
            FROM tags
            {where}
            ORDER BY kind, name
            """,
            params,
        ).fetchall()
        return [self._public_tag(row) for row in rows]

    def _public_tag(self, row: Any) -> dict[str, Any]:
        return {"kind": row["kind"], "slug": row["slug"], "name": row["name"]}

    def _tags_by_kind(self, tags: list[dict[str, Any]], kind: str) -> list[dict[str, Any]]:
        return [tag for tag in tags if tag["kind"] == kind]

    def _tags_for_subject(
        self,
        conn: Any,
        join_table: str,
        subject_column: str,
        subject_id: int,
        kind: str | None = None,
    ) -> list[dict[str, Any]]:
        params: list[Any] = [subject_id, self._required_user_id()]
        kind_filter = ""
        if kind is not None:
            kind_filter = "AND tags.kind = ?"
            params.append(self._validate_tag_kind(kind))
        rows = conn.execute(
            f"""
            SELECT tags.kind, tags.slug, tags.name
            FROM tags
            JOIN {join_table} ON {join_table}.tag_id = tags.id
            WHERE {join_table}.{subject_column} = ?
              AND (tags.user_id = ? OR tags.user_id IS NULL)
            {kind_filter}
            ORDER BY tags.kind, tags.name
            """,
            params,
        ).fetchall()
        return [self._public_tag(row) for row in rows]

    def _replace_subject_tags(
        self,
        conn: Any,
        join_table: str,
        subject_column: str,
        subject_id: int,
        kind: str,
        labels: Any,
    ) -> None:
        kind_value = self._validate_tag_kind(kind)
        conn.execute(
            f"""
            DELETE FROM {join_table}
            WHERE {subject_column} = ?
              AND tag_id IN (SELECT id FROM tags WHERE kind = ?)
            """,
            (subject_id, kind_value),
        )
        self._attach_subject_tags(conn, join_table, subject_column, subject_id, kind_value, labels)

    def _attach_subject_tags(
        self,
        conn: Any,
        join_table: str,
        subject_column: str,
        subject_id: int,
        kind: str,
        labels: Any,
    ) -> None:
        for label in self._tag_labels(labels):
            tag_id = self._upsert_tag(conn, kind, label)
            conn.execute(
                f"""
                INSERT OR IGNORE INTO {join_table} ({subject_column}, tag_id)
                VALUES (?, ?)
                """,
                (subject_id, tag_id),
            )

    def _attach_tag_inputs(
        self,
        conn: Any,
        join_table: str,
        subject_column: str,
        subject_id: int,
        tag_inputs: dict[str, Any],
    ) -> None:
        for kind, labels in tag_inputs.items():
            if labels is not None:
                self._attach_subject_tags(
                    conn,
                    join_table,
                    subject_column,
                    subject_id,
                    kind,
                    labels,
                )

    def _replace_hypothesis_tag_inputs(
        self,
        conn: Any,
        hypothesis_id: int,
        tag_inputs: dict[str, Any],
    ) -> None:
        for kind, labels in tag_inputs.items():
            self._replace_subject_tags(
                conn,
                "hypothesis_tags",
                "hypothesis_id",
                hypothesis_id,
                kind,
                labels,
            )

    def _copy_subject_tags(
        self,
        conn: Any,
        join_table: str,
        subject_column: str,
        source_id: int,
        target_id: int,
    ) -> None:
        conn.execute(
            f"""
            INSERT OR IGNORE INTO {join_table} ({subject_column}, tag_id)
            SELECT ?, tag_id
            FROM {join_table}
            WHERE {subject_column} = ?
            """,
            (target_id, source_id),
        )

    def _decorate_hypothesis(self, conn: Any, hypothesis: dict[str, Any]) -> dict[str, Any]:
        return self._decorate_subject(conn, hypothesis, "hypothesis_tags", "hypothesis_id")

    def _decorate_subject(
        self,
        conn: Any,
        item: dict[str, Any],
        join_table: str,
        subject_column: str,
    ) -> dict[str, Any]:
        tags = self._tags_for_subject(conn, join_table, subject_column, item["id"])
        item["tags"] = tags
        item["audience_tags"] = self._tags_by_kind(tags, "audience")
        item["channel_tags"] = self._tags_by_kind(tags, "channel")
        return item


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "tag"

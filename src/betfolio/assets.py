# mypy: disable-error-code=attr-defined
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from betfolio.db import row_to_dict
from betfolio.domain_types import ASSET_KINDS, ASSET_LINK_TYPES, ASSET_STATUSES, now_iso, slugify
from betfolio.errors import BetfolioError, NotFoundError, ValidationError

if TYPE_CHECKING:
    from betfolio.db import Database as DatabaseType


class AssetMixin:
    if TYPE_CHECKING:
        db: DatabaseType

    def get_bet(self, slug: str) -> dict[str, Any]:
        raise NotImplementedError

    def get_active_hypothesis(self, slug: str) -> dict[str, Any]:
        raise NotImplementedError

    def create_asset(
        self,
        kind: str,
        name: str,
        summary: str = "",
        content: str = "",
        reference_url: str = "",
        status: str = "active",
        audience_tags: Any = None,
        channel_tags: Any = None,
        source_links: Any = None,
        source_bet_slug: str = "",
        source_playbook_slug: str = "",
    ) -> dict[str, Any]:
        values = self._asset_values(kind, name, summary, content, reference_url, status)
        with self.db.connect() as conn:
            links = self._asset_source_links(
                conn,
                source_links,
                source_bet_slug=source_bet_slug,
                source_playbook_slug=source_playbook_slug,
            )
            cursor = conn.execute(
                """
                INSERT INTO assets (
                    user_id, slug, kind, name, summary, content, reference_url, status,
                    created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    self._required_user_id(),
                    self._unique_asset_slug(conn, values["name"]),
                    values["kind"],
                    values["name"],
                    values["summary"],
                    values["content"],
                    values["reference_url"],
                    values["status"],
                    now_iso(),
                    now_iso(),
                ),
            )
            asset_id = cursor.lastrowid
            if asset_id is None:
                raise BetfolioError("Failed to create asset.")
            self._replace_asset_tag_inputs(
                conn,
                int(asset_id),
                {"audience": audience_tags, "channel": channel_tags},
            )
            self._replace_asset_links(conn, int(asset_id), links)
            return self._asset_by_id(conn, int(asset_id), include_content=True)

    def create_asset_for_bet(
        self,
        slug: str,
        kind: str,
        name: str,
        summary: str = "",
        content: str = "",
        reference_url: str = "",
        audience_tags: Any = None,
        channel_tags: Any = None,
    ) -> dict[str, Any]:
        bet = self.get_bet(slug)
        hypothesis = self.get_active_hypothesis(slug)
        return self.create_asset(
            kind=kind,
            name=name,
            summary=summary,
            content=content,
            reference_url=reference_url,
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
            source_links=[
                {"target_type": "bet", "target_id": bet["id"]},
                {"target_type": "hypothesis", "target_id": hypothesis["id"]},
            ],
        )

    def edit_asset(
        self,
        asset_slug: str,
        kind: str,
        name: str,
        summary: str = "",
        content: str = "",
        reference_url: str = "",
        status: str = "active",
        audience_tags: Any = None,
        channel_tags: Any = None,
        source_links: Any = None,
        source_bet_slug: str = "",
        source_playbook_slug: str = "",
    ) -> dict[str, Any]:
        values = self._asset_values(kind, name, summary, content, reference_url, status)
        with self.db.connect() as conn:
            row = self._asset_row(conn, asset_slug)
            if row is None:
                raise NotFoundError(f"Asset not found: {asset_slug}")
            links = self._asset_source_links(
                conn,
                source_links,
                source_bet_slug=source_bet_slug,
                source_playbook_slug=source_playbook_slug,
            )
            conn.execute(
                """
                UPDATE assets
                SET kind = ?, name = ?, summary = ?, content = ?, reference_url = ?,
                    status = ?, updated_at = ?
                WHERE id = ? AND user_id = ?
                """,
                (
                    values["kind"],
                    values["name"],
                    values["summary"],
                    values["content"],
                    values["reference_url"],
                    values["status"],
                    now_iso(),
                    row["id"],
                    self._required_user_id(),
                ),
            )
            self._replace_asset_tag_inputs(
                conn,
                int(row["id"]),
                {"audience": audience_tags, "channel": channel_tags},
            )
            if source_links is not None or source_bet_slug or source_playbook_slug:
                self._replace_asset_links(conn, int(row["id"]), links)
            return self._asset_by_id(conn, int(row["id"]), include_content=True)

    def archive_asset(self, asset_slug: str) -> dict[str, Any]:
        with self.db.connect() as conn:
            row = self._asset_row(conn, asset_slug)
            if row is None:
                raise NotFoundError(f"Asset not found: {asset_slug}")
            conn.execute(
                """
                UPDATE assets
                SET status = 'archived', updated_at = ?
                WHERE id = ? AND user_id = ?
                """,
                (now_iso(), row["id"], self._required_user_id()),
            )
            return self._asset_by_id(conn, int(row["id"]), include_content=True)

    def asset_library(
        self,
        filters: dict[str, Any] | None = None,
        include_content: bool = False,
    ) -> dict[str, Any]:
        active_filters = self._asset_filters(filters)
        return {
            "assets": self.list_assets(active_filters, include_content=include_content),
            "filters": active_filters,
            "kinds": sorted(ASSET_KINDS),
            "statuses": list(ASSET_STATUSES),
            "tags": self.taxonomy(),
        }

    def list_assets(
        self,
        filters: dict[str, Any] | None = None,
        include_content: bool = False,
    ) -> list[dict[str, Any]]:
        active_filters = self._asset_filters(filters)
        with self.db.connect() as conn:
            params: list[Any] = []
            clauses = ["assets.user_id = ?"]
            params.append(self._required_user_id())
            if active_filters.get("status"):
                clauses.append("assets.status = ?")
                params.append(active_filters["status"])
            if active_filters.get("kind"):
                clauses.append("assets.kind = ?")
                params.append(active_filters["kind"])
            if active_filters.get("tag"):
                clauses.append(
                    """
                    EXISTS (
                        SELECT 1
                        FROM asset_tags
                        JOIN tags ON tags.id = asset_tags.tag_id
                        WHERE asset_tags.asset_id = assets.id
                          AND tags.slug = ?
                    )
                    """
                )
                params.append(active_filters["tag"])
            if active_filters.get("source_bet"):
                bet = self.get_bet(active_filters["source_bet"])
                clauses.append(
                    """
                    EXISTS (
                        SELECT 1 FROM asset_links
                        WHERE asset_links.asset_id = assets.id
                          AND asset_links.target_type = 'bet'
                          AND asset_links.target_id = ?
                    )
                    """
                )
                params.append(bet["id"])
            if active_filters.get("source_playbook"):
                playbook = self._asset_playbook_row(conn, active_filters["source_playbook"])
                if playbook is None:
                    raise NotFoundError(f"Playbook not found: {active_filters['source_playbook']}")
                clauses.append(
                    """
                    EXISTS (
                        SELECT 1 FROM asset_links
                        WHERE asset_links.asset_id = assets.id
                          AND asset_links.target_type = 'playbook'
                          AND asset_links.target_id = ?
                    )
                    """
                )
                params.append(playbook["id"])
            where = "WHERE " + " AND ".join(clauses) if clauses else ""
            rows = conn.execute(
                f"""
                SELECT *
                FROM assets
                {where}
                ORDER BY updated_at DESC, created_at DESC, id DESC
                LIMIT 100
                """,
                params,
            ).fetchall()
            return [self._public_asset(conn, dict(row), include_content) for row in rows]

    def get_asset(self, asset_slug: str) -> dict[str, Any]:
        with self.db.connect() as conn:
            row = self._asset_row(conn, asset_slug)
            if row is None:
                raise NotFoundError(f"Asset not found: {asset_slug}")
            return self._public_asset(conn, dict(row), include_content=True)

    def assets_for_bet(self, slug: str, limit: int = 10) -> list[dict[str, Any]]:
        bet = self.get_bet(slug)
        with self.db.connect() as conn:
            rows = conn.execute(
                """
                SELECT assets.*
                FROM assets
                JOIN asset_links ON asset_links.asset_id = assets.id
                WHERE asset_links.target_type = 'bet'
                  AND asset_links.target_id = ?
                  AND assets.user_id = ?
                ORDER BY assets.updated_at DESC, assets.id DESC
                LIMIT ?
                """,
                (bet["id"], self._required_user_id(), limit),
            ).fetchall()
            return [self._public_asset(conn, dict(row), include_content=False) for row in rows]

    def _asset_values(
        self,
        kind: str,
        name: str,
        summary: str,
        content: str,
        reference_url: str,
        status: str,
    ) -> dict[str, str]:
        values = {
            "kind": kind.strip().lower(),
            "name": name.strip(),
            "summary": summary.strip(),
            "content": content.strip(),
            "reference_url": reference_url.strip(),
            "status": status.strip() or "active",
        }
        missing = []
        if not values["name"]:
            missing.append("name")
        if not values["summary"] and not values["content"]:
            missing.extend(["summary", "content"])
        if values["kind"] not in ASSET_KINDS:
            missing.append("kind")
        if values["status"] not in ASSET_STATUSES:
            missing.append("status")
        if missing:
            raise ValidationError("Asset has missing or invalid fields.", missing)
        return values

    def _asset_filters(self, filters: dict[str, Any] | None) -> dict[str, str]:
        filters = filters or {}
        active: dict[str, str] = {}
        status = str(filters.get("status", "active")).strip()
        if status and status != "all":
            if status not in ASSET_STATUSES:
                raise ValidationError("Asset status is invalid.", ["status"])
            active["status"] = status
        kind = str(filters.get("kind", "")).strip().lower()
        if kind:
            if kind not in ASSET_KINDS:
                raise ValidationError("Asset kind is invalid.", ["kind"])
            active["kind"] = kind
        tag = str(filters.get("tag", "")).strip().lstrip("#")
        if tag:
            active["tag"] = slugify(tag)
        source_bet = str(filters.get("source_bet", "")).strip()
        if source_bet:
            active["source_bet"] = source_bet
        source_playbook = str(filters.get("source_playbook", "")).strip()
        if source_playbook:
            active["source_playbook"] = source_playbook
        return active

    def _asset_source_links(
        self,
        conn: Any,
        source_links: Any,
        source_bet_slug: str = "",
        source_playbook_slug: str = "",
    ) -> list[tuple[str, int]]:
        raw_links = self._raw_asset_links(source_links)
        if source_bet_slug.strip():
            bet = row_to_dict(
                conn.execute(
                    "SELECT id FROM bets WHERE slug = ? AND user_id = ?",
                    (source_bet_slug.strip(), self._required_user_id()),
                ).fetchone()
            )
            if bet is None:
                raise NotFoundError(f"Bet not found: {source_bet_slug}")
            raw_links.append({"target_type": "bet", "target_id": bet["id"]})
        if source_playbook_slug.strip():
            playbook = self._asset_playbook_row(conn, source_playbook_slug.strip())
            if playbook is None:
                raise NotFoundError(f"Playbook not found: {source_playbook_slug}")
            raw_links.append({"target_type": "playbook", "target_id": playbook["id"]})
        links = []
        seen = set()
        for raw_link in raw_links:
            target_type = str(raw_link.get("target_type", "")).strip()
            if target_type not in ASSET_LINK_TYPES:
                raise ValidationError("Asset source type is invalid.", ["source_links"])
            target_id = self._asset_target_id(raw_link.get("target_id"), "source_links")
            self._validate_asset_link_target(conn, target_type, target_id)
            key = (target_type, target_id)
            if key not in seen:
                links.append(key)
                seen.add(key)
        return links

    def _raw_asset_links(self, source_links: Any) -> list[dict[str, Any]]:
        if source_links is None or source_links == "":
            return []
        if isinstance(source_links, dict):
            return [source_links]
        if isinstance(source_links, list | tuple):
            return [dict(item) for item in source_links]
        raise ValidationError("Asset source links are invalid.", ["source_links"])

    def _asset_target_id(self, value: Any, field: str) -> int:
        try:
            target_id = int(str(value).strip())
        except (TypeError, ValueError) as exc:
            raise ValidationError("Asset source id is invalid.", [field]) from exc
        if target_id <= 0:
            raise ValidationError("Asset source id is invalid.", [field])
        return target_id

    def _validate_asset_link_target(self, conn: Any, target_type: str, target_id: int) -> None:
        table = {
            "bet": "bets",
            "hypothesis": "hypotheses",
            "playbook": "playbooks",
            "exposure": "exposures",
            "signal": "signals",
            "decision": "decisions",
            "build-log": "build_log_entries",
        }[target_type]
        user_clause = "" if target_type == "playbook" else " AND user_id = ?"
        params: tuple[Any, ...] = (target_id,)
        if target_type != "playbook":
            params = (target_id, self._required_user_id())
        if (
            conn.execute(f"SELECT 1 FROM {table} WHERE id = ?{user_clause}", params).fetchone()
            is None
        ):
            raise ValidationError("Asset source was not found.", ["source_links"])

    def _replace_asset_links(
        self,
        conn: Any,
        asset_id: int,
        links: list[tuple[str, int]],
    ) -> None:
        conn.execute("DELETE FROM asset_links WHERE asset_id = ?", (asset_id,))
        for target_type, target_id in links:
            conn.execute(
                """
                INSERT OR IGNORE INTO asset_links (asset_id, target_type, target_id)
                VALUES (?, ?, ?)
                """,
                (asset_id, target_type, target_id),
            )

    def _replace_asset_tag_inputs(
        self,
        conn: Any,
        asset_id: int,
        tag_inputs: dict[str, Any],
    ) -> None:
        for kind, labels in tag_inputs.items():
            if labels is not None:
                self._replace_subject_tags(
                    conn,
                    "asset_tags",
                    "asset_id",
                    asset_id,
                    kind,
                    labels,
                )

    def _asset_row(self, conn: Any, asset_slug: str) -> Any:
        return conn.execute(
            "SELECT * FROM assets WHERE (slug = ? OR name = ?) AND user_id = ?",
            (asset_slug, asset_slug, self._required_user_id()),
        ).fetchone()

    def _asset_by_id(self, conn: Any, asset_id: int, include_content: bool) -> dict[str, Any]:
        row = row_to_dict(
            conn.execute(
                "SELECT * FROM assets WHERE id = ? AND user_id = ?",
                (asset_id, self._required_user_id()),
            ).fetchone()
        )
        if row is None:
            raise BetfolioError("Failed to load asset.")
        return self._public_asset(conn, row, include_content)

    def _unique_asset_slug(self, conn: Any, name: str) -> str:
        base_slug = slugify(name)
        slug = base_slug
        suffix = 2
        while conn.execute("SELECT 1 FROM assets WHERE slug = ?", (slug,)).fetchone():
            slug = f"{base_slug}-{suffix}"
            suffix += 1
        return slug

    def _public_asset(
        self,
        conn: Any,
        asset: dict[str, Any],
        include_content: bool,
    ) -> dict[str, Any]:
        tags = self._tags_for_subject(conn, "asset_tags", "asset_id", asset["id"])
        item = {
            "slug": asset["slug"],
            "kind": asset["kind"],
            "name": asset["name"],
            "summary": asset["summary"],
            "reference_url": asset["reference_url"],
            "status": asset["status"],
            "has_content": bool(asset["content"]),
            "tags": tags,
            "audience_tags": self._tags_by_kind(tags, "audience"),
            "channel_tags": self._tags_by_kind(tags, "channel"),
            "source": self._asset_source(conn, asset["id"]),
            "created_at": asset["created_at"],
            "updated_at": asset["updated_at"],
        }
        if include_content:
            item["content"] = asset["content"]
        return item

    def _asset_source(self, conn: Any, asset_id: int) -> dict[str, list[dict[str, Any]]]:
        rows = conn.execute(
            """
            SELECT target_type, target_id
            FROM asset_links
            WHERE asset_id = ?
            ORDER BY target_type, target_id
            """,
            (asset_id,),
        ).fetchall()
        source: dict[str, list[dict[str, Any]]] = {}
        for row in rows:
            summary = self._asset_source_summary(conn, row["target_type"], int(row["target_id"]))
            if summary:
                source.setdefault(row["target_type"], []).append(summary)
        return source

    def _asset_source_summary(
        self,
        conn: Any,
        target_type: str,
        target_id: int,
    ) -> dict[str, Any] | None:
        if target_type == "bet":
            return row_to_dict(
                conn.execute(
                    "SELECT slug, name, stage, status FROM bets WHERE id = ? AND user_id = ?",
                    (target_id, self._required_user_id()),
                ).fetchone()
            )
        if target_type == "hypothesis":
            return row_to_dict(
                conn.execute(
                    """
                    SELECT version, status, audience, primary_channel
                    FROM hypotheses
                    WHERE id = ? AND user_id = ?
                    """,
                    (target_id, self._required_user_id()),
                ).fetchone()
            )
        if target_type == "playbook":
            return row_to_dict(
                conn.execute(
                    """
                    SELECT slug, name, summary, is_default
                    FROM playbooks
                    WHERE id = ? AND (user_id = ? OR user_id IS NULL)
                    """,
                    (target_id, self._required_user_id()),
                ).fetchone()
            )
        if target_type == "exposure":
            return row_to_dict(
                conn.execute(
                    """
                    SELECT channel, audience, count, occurred_at
                    FROM exposures
                    WHERE id = ? AND user_id = ?
                    """,
                    (target_id, self._required_user_id()),
                ).fetchone()
            )
        if target_type == "signal":
            return row_to_dict(
                conn.execute(
                    """
                    SELECT kind, weight, value, occurred_at
                    FROM signals
                    WHERE id = ? AND user_id = ?
                    """,
                    (target_id, self._required_user_id()),
                ).fetchone()
            )
        if target_type == "decision":
            return row_to_dict(
                conn.execute(
                    "SELECT decision_type, decided_at FROM decisions WHERE id = ? AND user_id = ?",
                    (target_id, self._required_user_id()),
                ).fetchone()
            )
        return row_to_dict(
            conn.execute(
                """
                SELECT title, status, source_type, published_at
                FROM build_log_entries
                WHERE id = ? AND user_id = ?
                """,
                (target_id, self._required_user_id()),
            ).fetchone()
        )

    def _asset_playbook_row(self, conn: Any, playbook_slug: str) -> Any:
        return conn.execute(
            """
            SELECT id, slug, name
            FROM playbooks
            WHERE (slug = ? OR name = ?) AND (user_id = ? OR user_id IS NULL)
            """,
            (playbook_slug, playbook_slug, self._required_user_id()),
        ).fetchone()

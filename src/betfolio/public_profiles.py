# mypy: disable-error-code=attr-defined
from __future__ import annotations

import json
import re
from typing import TYPE_CHECKING, Any

from betfolio.auth import user_context
from betfolio.db import row_to_dict
from betfolio.domain_types import STAGES, is_public_visibility, now_iso, public_safe_visibility
from betfolio.errors import NotFoundError, ValidationError

if TYPE_CHECKING:
    from betfolio.db import Database as DatabaseType

PROFILE_HANDLE_RE = re.compile(r"^[a-z0-9][a-z0-9-]*[a-z0-9]$|^[a-z0-9]$")
LIVE_STAGES = {"launch", "signal", "decision"}
BUILDING_STAGES = set(STAGES) - LIVE_STAGES


class PublicProfileMixin:
    if TYPE_CHECKING:
        db: DatabaseType

    def public_profile_settings(self) -> dict[str, Any]:
        user_id = self._required_user_id()
        with self.db.connect() as conn:
            row = conn.execute(
                "SELECT * FROM portfolio_profiles WHERE user_id = ?",
                (user_id,),
            ).fetchone()
        profile = row_to_dict(row)
        if profile is None:
            profile = {
                "id": None,
                "user_id": user_id,
                "handle": "",
                "display_name": "",
                "bio": "",
                "links": "[]",
                "public_enabled": 0,
                "updated_at": "",
            }
        return self._public_profile_settings(profile)

    def update_public_profile(
        self,
        handle: str,
        display_name: str = "",
        bio: str = "",
        links: Any = None,
        public_enabled: bool = False,
    ) -> dict[str, Any]:
        handle_value = self._normalize_profile_handle(handle)
        link_items = self._profile_links(links)
        user_id = self._required_user_id()
        with self.db.connect() as conn:
            conn.execute(
                """
                INSERT INTO portfolio_profiles (
                    user_id, handle, display_name, bio, links, public_enabled, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    handle = excluded.handle,
                    display_name = excluded.display_name,
                    bio = excluded.bio,
                    links = excluded.links,
                    public_enabled = excluded.public_enabled,
                    updated_at = excluded.updated_at
                """,
                (
                    user_id,
                    handle_value,
                    display_name.strip(),
                    bio.strip(),
                    json.dumps(link_items),
                    1 if public_enabled else 0,
                    now_iso(),
                ),
            )
        return self.public_profile_settings()

    def public_profile(self, handle: str) -> dict[str, Any]:
        sections: dict[str, list[dict[str, Any]]] = {"live": [], "building": [], "parked": []}
        with self.db.connect() as conn:
            profile_row = conn.execute(
                """
                SELECT * FROM portfolio_profiles
                WHERE handle = ? AND public_enabled = 1
                """,
                (handle,),
            ).fetchone()
            if profile_row is None:
                raise NotFoundError("Public profile not found.")
            profile = self._public_profile_settings(dict(profile_row))
            owner_user_id = int(profile_row["user_id"])
            rows = conn.execute(
                """
                SELECT * FROM bets
                WHERE user_id = ?
                ORDER BY updated_at DESC, created_at DESC, id DESC
                """,
                (owner_user_id,),
            ).fetchall()
            for row in rows:
                bet = dict(row)
                if not is_public_visibility(bet.get("visibility")):
                    continue
                section = self._public_bet_section(bet)
                if section is None:
                    continue
                active = row_to_dict(
                    conn.execute(
                        """
                        SELECT * FROM hypotheses
                        WHERE bet_id = ? AND user_id = ? AND status = 'active'
                        ORDER BY version DESC
                        LIMIT 1
                        """,
                        (bet["id"], owner_user_id),
                    ).fetchone()
                )
                if active is None:
                    continue
                with user_context(owner_user_id):
                    hypothesis = self._decorate_hypothesis(conn, active)
                decision = self._latest_public_decision(conn, bet["id"])
                build_log_entries = []
                if public_safe_visibility(bet.get("visibility")) in {"build-log", "public"}:
                    build_log_entries = self._public_build_log_entries_for_bet(conn, bet["id"])
                sections[section].append(
                    self._public_bet_card(bet, hypothesis, decision, build_log_entries)
                )
        return {
            "profile": profile,
            "sections": sections,
            "has_bets": any(sections.values()),
        }

    def _public_profile_settings(self, profile: dict[str, Any]) -> dict[str, Any]:
        links = self._profile_links(profile.get("links", "[]"))
        handle = str(profile.get("handle") or "")
        return {
            "handle": handle,
            "display_name": str(profile.get("display_name") or ""),
            "bio": str(profile.get("bio") or ""),
            "links": links,
            "links_text": "\n".join(f"{link['label']} | {link['url']}" for link in links),
            "public_enabled": bool(profile.get("public_enabled")),
            "public_path": f"/u/{handle}" if handle else "",
            "updated_at": str(profile.get("updated_at") or ""),
        }

    def _normalize_profile_handle(self, value: str) -> str:
        raw = value.strip().lower()
        handle = re.sub(r"[^a-z0-9]+", "-", raw).strip("-")
        if not handle or not PROFILE_HANDLE_RE.match(handle):
            raise ValidationError("Profile handle is invalid.", ["handle"])
        return handle

    def _profile_links(self, value: Any) -> list[dict[str, str]]:
        if value is None:
            return []
        if isinstance(value, str):
            return self._profile_links_from_string(value)
        if isinstance(value, list | tuple):
            links = []
            for item in value:
                if isinstance(item, dict):
                    label = str(item.get("label") or item.get("url") or "").strip()
                    url = str(item.get("url") or "").strip()
                    if label and url:
                        links.append({"label": label, "url": url})
            return links
        return []

    def _profile_links_from_string(self, value: str) -> list[dict[str, str]]:
        source = value.strip()
        if not source:
            return []
        if source.startswith("["):
            try:
                return self._profile_links(json.loads(source))
            except json.JSONDecodeError:
                return []
        links = []
        for line in source.splitlines():
            line = line.strip()
            if not line:
                continue
            if "|" in line:
                label, url = [part.strip() for part in line.split("|", 1)]
            else:
                label = url = line
            if label and url:
                links.append({"label": label, "url": url})
        return links

    def _public_bet_section(self, bet: dict[str, Any]) -> str | None:
        if bet["status"] == "parked":
            return "parked"
        if bet["status"] != "active":
            return None
        if bet["stage"] in LIVE_STAGES:
            return "live"
        if bet["stage"] in BUILDING_STAGES:
            return "building"
        return None

    def _public_bet_card(
        self,
        bet: dict[str, Any],
        hypothesis: dict[str, Any],
        decision: dict[str, Any] | None,
        build_log_entries: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        visibility = public_safe_visibility(bet.get("visibility"))
        card = {
            "slug": bet["slug"],
            "name": bet["name"],
            "stage": bet["stage"],
            "status": bet["status"],
            "visibility": visibility,
            "summary": self._public_bet_summary(bet),
            "audience": "",
            "pain": "",
            "primary_channel": "",
            "price_hypothesis": "",
            "tags": [],
            "decision": decision,
            "build_log_entries": build_log_entries or [],
        }
        if visibility == "public":
            card.update(
                {
                    "audience": hypothesis["audience"],
                    "pain": hypothesis["pain"],
                    "primary_channel": hypothesis["primary_channel"],
                    "price_hypothesis": hypothesis["price_hypothesis"],
                    "tags": hypothesis["tags"],
                }
            )
        return card

    def _public_bet_summary(self, bet: dict[str, Any]) -> str:
        if bet["status"] == "parked":
            return "Parked for now."
        if bet["stage"] in LIVE_STAGES:
            return "Live and collecting market signal."
        return "Building toward a public launch."

    def _latest_public_decision(self, conn: Any, bet_id: int) -> dict[str, Any] | None:
        row = conn.execute(
            """
            SELECT decision_type, decided_at
            FROM decisions
            WHERE bet_id = ?
            ORDER BY decided_at DESC, id DESC
            LIMIT 1
            """,
            (bet_id,),
        ).fetchone()
        if row is None:
            return None
        return {"decision_type": row["decision_type"], "decided_at": row["decided_at"]}

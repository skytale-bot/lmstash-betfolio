# mypy: disable-error-code=attr-defined
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from betfolio.db import row_to_dict
from betfolio.domain_types import now_iso
from betfolio.errors import ValidationError

if TYPE_CHECKING:
    from betfolio.db import Database as DatabaseType

SIGNAL_SCORES = {"high": 45, "medium": 25, "low": 5}
MAX_PER_BET = 3
MAX_RECOMMENDATIONS = 24


class RecommendationsMixin:
    if TYPE_CHECKING:
        db: DatabaseType

    def recommendations(
        self,
        filters: dict[str, Any] | None = None,
        limit: int = MAX_RECOMMENDATIONS,
        per_bet_limit: int = MAX_PER_BET,
        include_dismissed: bool = False,
    ) -> list[dict[str, Any]]:
        active_filters = self._flywheel_filters(filters)
        user_id = self._required_user_id()
        with self.db.connect() as conn:
            dismissed = self._dismissed_nudge_keys(conn) if not include_dismissed else set()
            latest_decisions = self._latest_decisions_by_bet(conn)
            bets = [
                dict(row)
                for row in conn.execute(
                    "SELECT * FROM bets WHERE user_id = ?", (user_id,)
                ).fetchall()
            ]
            targets = [
                bet
                for bet in bets
                if bet["status"] in {"active", "parked"}
                and self._recommendation_target_matches(conn, bet, active_filters, latest_decisions)
            ]
            playbooks = [
                dict(row)
                for row in conn.execute(
                    """
                    SELECT * FROM playbooks
                    WHERE user_id = ? OR user_id IS NULL
                    ORDER BY is_default DESC, name
                    """,
                    (user_id,),
                ).fetchall()
            ]
            nudges: list[dict[str, Any]] = []
            for target in targets:
                hypothesis = row_to_dict(self._active_hypothesis_row(conn, target["id"]))
                if hypothesis is None:
                    continue
                hypothesis = self._decorate_hypothesis(conn, hypothesis)
                candidates = [
                    *self._playbook_recommendations(conn, target, hypothesis, playbooks),
                    *self._warning_recommendations(conn, target, hypothesis),
                ]
                candidates = [
                    nudge
                    for nudge in candidates
                    if nudge["key"] not in dismissed
                    and self._recommendation_matches_filters(nudge, active_filters)
                ]
                candidates = sorted(
                    candidates,
                    key=lambda nudge: (-nudge["score"], nudge["type"], nudge["key"]),
                )[:per_bet_limit]
                nudges.extend(candidates)
        return sorted(nudges, key=lambda nudge: (-nudge["score"], nudge["key"]))[:limit]

    def dismiss_recommendation_nudge(
        self,
        nudge_key: str,
        reason: str = "",
    ) -> dict[str, Any]:
        nudge = self._nudge_by_key(nudge_key)
        with self.db.connect() as conn:
            self._store_dismissed_nudge(conn, nudge["key"], nudge["target"]["bet"]["slug"], reason)
        return {"nudge": nudge, "dismissed": True}

    def apply_recommendation_nudge(
        self,
        nudge_key: str,
        notes: str,
    ) -> dict[str, Any]:
        nudge = self._nudge_by_key(nudge_key)
        if nudge["type"] != "playbook":
            raise ValidationError("Only playbook recommendation nudges can be applied.", ["nudge"])
        source = nudge["source"]
        playbook_slug = source.get("playbook", {}).get("slug", "")
        if not playbook_slug:
            raise ValidationError("Recommendation is missing a playbook.", ["playbook"])
        result = self.apply_playbook(
            slug=nudge["target"]["bet"]["slug"],
            playbook_slug=playbook_slug,
            notes=notes,
        )
        with self.db.connect() as conn:
            self._store_dismissed_nudge(
                conn,
                nudge["key"],
                nudge["target"]["bet"]["slug"],
                "applied",
            )
        return {**result, "nudge": nudge}

    def _nudge_by_key(self, nudge_key: str) -> dict[str, Any]:
        key = nudge_key.strip()
        if ":" not in key:
            raise ValidationError("Recommendation nudge key is invalid.", ["nudge_key"])
        matches = [
            nudge for nudge in self.recommendations(include_dismissed=True) if nudge["key"] == key
        ]
        if not matches:
            raise ValidationError("Recommendation nudge was not found.", ["nudge_key"])
        return matches[0]

    def _playbook_recommendations(
        self,
        conn: Any,
        target: dict[str, Any],
        hypothesis: dict[str, Any],
        playbooks: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        target_tags = hypothesis["tags"]
        nudges = []
        for playbook_row in playbooks:
            if self._playbook_already_applied(
                conn,
                target["id"],
                hypothesis["id"],
                playbook_row["id"],
            ):
                continue
            playbook = self._public_playbook(conn, playbook_row)
            source_bet = playbook["source"].get("bet")
            if source_bet and source_bet["slug"] == target["slug"]:
                continue
            matched_tags = self._matched_tags(target_tags, playbook["tags"])
            if not matched_tags:
                continue
            source_signal = self._playbook_source_signal(conn, playbook_row)
            application_count = self._playbook_application_count(conn, playbook_row["id"])
            score = self._playbook_score(playbook, matched_tags, source_signal, application_count)
            rationale = self._playbook_rationale(playbook, matched_tags, source_signal)
            nudges.append(
                {
                    "key": self._nudge_key(
                        "playbook",
                        target["slug"],
                        playbook["slug"],
                        matched_tags,
                    ),
                    "type": "playbook",
                    "score": score,
                    "target": {
                        "bet": self._public_bet(target),
                        "hypothesis": self._public_hypothesis(hypothesis),
                    },
                    "matched_tags": matched_tags,
                    "rationale": rationale,
                    "next_action": f"Apply `{playbook['name']}` to the next marketing action.",
                    "source": {
                        "playbook": playbook,
                        "signal": source_signal,
                        "application_count": application_count,
                    },
                    "applyable": True,
                }
            )
        return nudges

    def _warning_recommendations(
        self,
        conn: Any,
        target: dict[str, Any],
        hypothesis: dict[str, Any],
    ) -> list[dict[str, Any]]:
        rows = conn.execute(
            """
            SELECT hypotheses.*, bets.slug AS bet_slug, bets.name AS bet_name,
                   bets.stage AS bet_stage, bets.status AS bet_status
            FROM hypotheses
            JOIN bets ON bets.id = hypotheses.bet_id
            WHERE hypotheses.status = 'archived'
              AND hypotheses.user_id = ?
              AND bets.user_id = ?
              AND bets.slug != ?
            ORDER BY hypotheses.archived_at DESC, hypotheses.id DESC
            """,
            (self._required_user_id(), self._required_user_id(), target["slug"]),
        ).fetchall()
        nudges = []
        for row in rows:
            archived = self._decorate_hypothesis(conn, dict(row))
            matched_tags = self._matched_tags(hypothesis["tags"], archived["tags"])
            if not matched_tags:
                continue
            source_bet = {
                "slug": row["bet_slug"],
                "name": row["bet_name"],
                "stage": row["bet_stage"],
                "status": row["bet_status"],
            }
            score = 20 + len(matched_tags) * 20 + (15 if archived["outcome"] else 0)
            nudges.append(
                {
                    "key": self._nudge_key(
                        "warning",
                        target["slug"],
                        f"{source_bet['slug']}-v{archived['version']}",
                        matched_tags,
                    ),
                    "type": "warning",
                    "score": score,
                    "target": {
                        "bet": self._public_bet(target),
                        "hypothesis": self._public_hypothesis(hypothesis),
                    },
                    "matched_tags": matched_tags,
                    "rationale": self._warning_rationale(source_bet, archived, matched_tags),
                    "next_action": "Check the archived outcome before repeating this play.",
                    "source": {
                        "bet": source_bet,
                        "hypothesis": self._public_hypothesis(archived),
                        "pivot_reason": archived["pivot_reason"],
                        "outcome": archived["outcome"],
                    },
                    "applyable": False,
                }
            )
        return nudges

    def _recommendation_target_matches(
        self,
        conn: Any,
        bet: dict[str, Any],
        filters: dict[str, str],
        latest_decisions: dict[int, dict[str, Any]],
    ) -> bool:
        hypothesis = row_to_dict(self._active_hypothesis_row(conn, bet["id"]))
        tags = []
        if hypothesis is not None:
            tags = self._tags_for_subject(
                conn,
                "hypothesis_tags",
                "hypothesis_id",
                hypothesis["id"],
            )
        return self._flywheel_record_matches(bet, tags, filters, latest_decisions)

    def _recommendation_matches_filters(
        self,
        nudge: dict[str, Any],
        filters: dict[str, str],
    ) -> bool:
        if filters.get("tag") and not self._has_tag(nudge["matched_tags"], filters["tag"]):
            return False
        if filters.get("weight"):
            source_signal = nudge["source"].get("signal")
            if nudge["type"] == "playbook" and (
                source_signal is None or source_signal.get("weight") != filters["weight"]
            ):
                return False
        return True

    def _matched_tags(
        self,
        target_tags: list[dict[str, Any]],
        source_tags: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        source_keys = {(tag["kind"], tag["slug"]) for tag in source_tags}
        return [tag for tag in target_tags if (tag["kind"], tag["slug"]) in source_keys]

    def _nudge_key(
        self,
        nudge_type: str,
        target_slug: str,
        source_slug: str,
        matched_tags: list[dict[str, Any]],
    ) -> str:
        tag_part = "+".join(tag["slug"] for tag in matched_tags)
        return f"{nudge_type}:{target_slug}:{source_slug}:{tag_part}"

    def _playbook_score(
        self,
        playbook: dict[str, Any],
        matched_tags: list[dict[str, Any]],
        source_signal: dict[str, Any] | None,
        application_count: int,
    ) -> int:
        score = 30 + len(matched_tags) * 25
        if source_signal is not None:
            score += SIGNAL_SCORES[source_signal["weight"]]
        if not playbook["is_default"]:
            score += 15
        score += min(application_count * 5, 20)
        return score

    def _playbook_rationale(
        self,
        playbook: dict[str, Any],
        matched_tags: list[dict[str, Any]],
        source_signal: dict[str, Any] | None,
    ) -> str:
        tag_text = ", ".join(f"#{tag['slug']}" for tag in matched_tags)
        evidence = ""
        if source_signal is not None:
            evidence = f" with {source_signal['weight']} {source_signal['kind']} signal"
        source = "seeded playbook" if playbook["is_default"] else "extracted playbook"
        return f"{source} matches {tag_text}{evidence}."

    def _warning_rationale(
        self,
        source_bet: dict[str, Any],
        archived: dict[str, Any],
        matched_tags: list[dict[str, Any]],
    ) -> str:
        tag_text = ", ".join(f"#{tag['slug']}" for tag in matched_tags)
        outcome = archived["outcome"] or "no outcome recorded"
        return f"{source_bet['name']} failed/pivoted on {tag_text}: {outcome}."

    def _playbook_source_signal(
        self,
        conn: Any,
        playbook_row: dict[str, Any],
    ) -> dict[str, Any] | None:
        if playbook_row.get("source_signal_id"):
            row = conn.execute(
                """
                SELECT kind, weight, source, value, occurred_at
                FROM signals
                WHERE id = ?
                  AND user_id = ?
                """,
                (playbook_row["source_signal_id"], self._required_user_id()),
            ).fetchone()
        elif playbook_row.get("source_hypothesis_id"):
            row = conn.execute(
                """
                SELECT kind, weight, source, value, occurred_at
                FROM signals
                WHERE hypothesis_id = ?
                  AND user_id = ?
                ORDER BY
                    CASE weight WHEN 'high' THEN 3 WHEN 'medium' THEN 2 ELSE 1 END DESC,
                    occurred_at DESC,
                    id DESC
                LIMIT 1
                """,
                (playbook_row["source_hypothesis_id"], self._required_user_id()),
            ).fetchone()
        else:
            row = None
        return row_to_dict(row)

    def _playbook_application_count(self, conn: Any, playbook_id: int) -> int:
        row = conn.execute(
            """
            SELECT COUNT(*) AS count
            FROM playbook_applications
            WHERE playbook_id = ? AND user_id = ?
            """,
            (playbook_id, self._required_user_id()),
        ).fetchone()
        return int(row["count"]) if row is not None else 0

    def _playbook_already_applied(
        self,
        conn: Any,
        bet_id: int,
        hypothesis_id: int,
        playbook_id: int,
    ) -> bool:
        row = conn.execute(
            """
            SELECT 1
            FROM playbook_applications
            WHERE bet_id = ? AND hypothesis_id = ? AND playbook_id = ? AND user_id = ?
            LIMIT 1
            """,
            (bet_id, hypothesis_id, playbook_id, self._required_user_id()),
        ).fetchone()
        return row is not None

    def _dismissed_nudge_keys(self, conn: Any) -> set[str]:
        rows = conn.execute(
            """
            SELECT nudge_key
            FROM dismissed_recommendation_nudges
            WHERE user_id = ?
              AND (expires_at IS NULL OR expires_at > ?)
            """,
            (self._required_user_id(), now_iso()),
        ).fetchall()
        return {row["nudge_key"] for row in rows}

    def _store_dismissed_nudge(
        self,
        conn: Any,
        nudge_key: str,
        bet_slug: str,
        reason: str,
    ) -> None:
        conn.execute(
            """
            INSERT INTO dismissed_recommendation_nudges (
                user_id, nudge_key, bet_slug, reason, dismissed_at
            )
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(user_id, nudge_key) DO UPDATE SET
                bet_slug = excluded.bet_slug,
                reason = excluded.reason,
                dismissed_at = excluded.dismissed_at
            """,
            (self._required_user_id(), nudge_key, bet_slug, reason.strip(), now_iso()),
        )

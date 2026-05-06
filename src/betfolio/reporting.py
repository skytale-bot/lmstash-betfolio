# mypy: disable-error-code=attr-defined
from __future__ import annotations

from collections import defaultdict
from typing import TYPE_CHECKING, Any

from betfolio.db import row_to_dict
from betfolio.domain_types import (
    BUILD_FOCUSED_STAGES,
    SIGNAL_WEIGHTS,
    STAGES,
    ValidationResult,
    slugify,
)

if TYPE_CHECKING:
    from betfolio.db import Database as DatabaseType


class ReportingMixin:
    if TYPE_CHECKING:
        db: DatabaseType

    def list_bets(self) -> list[dict[str, Any]]:
        user_id = self._required_user_id()
        with self.db.connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM bets
                WHERE user_id = ?
                ORDER BY created_at DESC, id DESC
                """,
                (user_id,),
            ).fetchall()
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
        recommendations_by_bet: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for nudge in self.recommendations(per_bet_limit=2):
            recommendations_by_bet[nudge["target"]["bet"]["slug"]].append(nudge)
        items = []
        for bet in self.list_bets():
            if bet["status"] not in {"active", "parked"}:
                continue
            hypothesis = self.get_active_hypothesis(bet["slug"])
            exposures = self.list_exposures(bet["slug"], limit=1)
            signals = self.list_signals(bet["slug"], limit=1)
            decisions = self.list_decisions(bet["slug"], limit=1)
            build_marketing_ratio = self.build_marketing_ratio(bet["slug"])
            money_signal_clock = self.money_signal_clock(bet["slug"])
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
            if build_marketing_ratio["status"] == "warning":
                reasons.append("Build work outpacing marketing")
                score += 55
            if money_signal_clock["status"] in {"missing", "stale"}:
                reasons.append("Money signal clock needs attention")
                score += 45
            elif money_signal_clock["status"] == "cooling":
                reasons.append("Money signal cooling")
                score += 15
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
                    "recommendations": recommendations_by_bet.get(bet["slug"], []),
                    "build_marketing_ratio": build_marketing_ratio,
                    "money_signal_clock": money_signal_clock,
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
            "build_sessions": self.list_build_sessions(slug, limit=10),
            "build_marketing_ratio": self.build_marketing_ratio(slug),
            "money_signal_clock": self.money_signal_clock(slug),
            "build_log_entries": self.list_build_log_entries(slug, limit=20),
            "assets": self.assets_for_bet(slug),
            "playbook_applications": self.list_playbook_applications(slug),
            "gate": {"ok": gate.ok, "missing": gate.missing},
            "tags": hypothesis["tags"],
        }

    def flywheel(self, filters: dict[str, Any] | None = None) -> dict[str, Any]:
        active_filters = self._flywheel_filters(filters)
        user_id = self._required_user_id()
        with self.db.connect() as conn:
            bets = [
                dict(row)
                for row in conn.execute(
                    "SELECT * FROM bets WHERE user_id = ?", (user_id,)
                ).fetchall()
            ]
            bet_by_id = {bet["id"]: bet for bet in bets}
            latest_decisions = self._latest_decisions_by_bet(conn)
            hypotheses = [
                self._decorate_hypothesis(conn, dict(row))
                for row in conn.execute(
                    """
                    SELECT * FROM hypotheses
                    WHERE user_id = ?
                    ORDER BY archived_at DESC, created_at DESC, id DESC
                    """,
                    (user_id,),
                ).fetchall()
            ]
            playbook_rows = [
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
            application_counts = self._playbook_application_counts(conn)
            applications = self._flywheel_applications(conn, bet_by_id, active_filters)
            reusable_assets = self._flywheel_assets(
                conn,
                bet_by_id,
                active_filters,
                latest_decisions,
            )

            filtered_hypotheses = [
                hypothesis
                for hypothesis in hypotheses
                if self._flywheel_record_matches(
                    bet_by_id.get(hypothesis["bet_id"]),
                    hypothesis["tags"],
                    active_filters,
                    latest_decisions,
                )
            ]
            playbooks = [
                self._flywheel_playbook(conn, playbook, application_counts.get(playbook["id"], 0))
                for playbook in playbook_rows
            ]
            reusable_playbooks = [
                playbook
                for playbook in playbooks
                if self._flywheel_playbook_matches(
                    playbook,
                    active_filters,
                    latest_decisions,
                    bet_by_id,
                )
            ]
            strong_signals = self._flywheel_signals(
                conn, bet_by_id, active_filters, latest_decisions
            )
            failed_hypotheses = [
                self._flywheel_failed_hypothesis(bet_by_id[hypothesis["bet_id"]], hypothesis)
                for hypothesis in filtered_hypotheses
                if hypothesis["status"] == "archived"
            ][:20]
            tag_repeats = self._flywheel_tag_repeats(
                filtered_hypotheses,
                reusable_playbooks,
                reusable_assets,
                bet_by_id,
            )
            recommendations = self.recommendations(active_filters)
        return {
            "summary": {
                "filters": active_filters,
                "bet_count": sum(
                    self._flywheel_record_matches(
                        bet,
                        [],
                        {key: value for key, value in active_filters.items() if key != "tag"},
                        latest_decisions,
                    )
                    for bet in bets
                ),
                "strong_signal_count": len(strong_signals),
                "failed_hypothesis_count": len(failed_hypotheses),
                "playbook_count": len(reusable_playbooks),
                "asset_count": len(reusable_assets),
                "application_count": len(applications),
                "recommendation_count": len(recommendations),
            },
            "tag_repeats": tag_repeats,
            "strong_signals": strong_signals,
            "failed_hypotheses": failed_hypotheses,
            "reusable_playbooks": reusable_playbooks,
            "reusable_assets": reusable_assets,
            "applications": applications,
            "recommendations": recommendations,
        }

    def _has_exposure(self, hypothesis_id: int) -> bool:
        with self.db.connect() as conn:
            row = conn.execute(
                "SELECT 1 FROM exposures WHERE hypothesis_id = ? AND user_id = ? LIMIT 1",
                (hypothesis_id, self._required_user_id()),
            ).fetchone()
        return row is not None

    def _strongest_signal(self, slug: str) -> dict[str, Any] | None:
        weights = {"high": 3, "medium": 2, "low": 1}
        signals = self.list_signals(slug, limit=20)
        if not signals:
            return None
        return sorted(signals, key=lambda signal: weights[signal["weight"]], reverse=True)[0]

    def _flywheel_filters(self, filters: dict[str, Any] | None) -> dict[str, str]:
        filters = filters or {}
        active: dict[str, str] = {}
        if filters.get("tag"):
            active["tag"] = slugify(str(filters["tag"]).lstrip("#"))
        if filters.get("stage") in STAGES:
            active["stage"] = str(filters["stage"])
        if filters.get("status"):
            active["status"] = str(filters["status"]).strip()
        decision = filters.get("decision")
        if decision:
            active["decision"] = str(decision).strip()
        weight = str(filters.get("weight", "")).strip().lower()
        if weight in SIGNAL_WEIGHTS:
            active["weight"] = weight
        return active

    def _latest_decisions_by_bet(self, conn: Any) -> dict[int, dict[str, Any]]:
        rows = conn.execute(
            """
            SELECT decisions.*
            FROM decisions
            JOIN (
                SELECT bet_id, MAX(id) AS id
                FROM decisions
                WHERE user_id = ?
                GROUP BY bet_id
            ) latest ON latest.id = decisions.id
            WHERE decisions.user_id = ?
            """,
            (self._required_user_id(), self._required_user_id()),
        ).fetchall()
        return {row["bet_id"]: dict(row) for row in rows}

    def _playbook_application_counts(self, conn: Any) -> dict[int, int]:
        rows = conn.execute(
            """
            SELECT playbook_id, COUNT(*) AS count
            FROM playbook_applications
            WHERE user_id = ?
            GROUP BY playbook_id
            """,
            (self._required_user_id(),),
        ).fetchall()
        return {row["playbook_id"]: row["count"] for row in rows}

    def _flywheel_signals(
        self,
        conn: Any,
        bet_by_id: dict[int, dict[str, Any]],
        filters: dict[str, str],
        latest_decisions: dict[int, dict[str, Any]],
    ) -> list[dict[str, Any]]:
        rows = conn.execute(
            """
            SELECT signals.*
            FROM signals
            WHERE user_id = ?
            ORDER BY occurred_at DESC, id DESC
            """,
            (self._required_user_id(),),
        ).fetchall()
        signals = []
        for row in rows:
            signal = self._decorate_subject(conn, dict(row), "signal_tags", "signal_id")
            if filters.get("weight"):
                if signal["weight"] != filters["weight"]:
                    continue
            elif signal["weight"] == "low":
                continue
            bet = bet_by_id.get(signal["bet_id"])
            hypothesis = row_to_dict(
                conn.execute(
                    "SELECT * FROM hypotheses WHERE id = ? AND user_id = ?",
                    (signal["hypothesis_id"], self._required_user_id()),
                ).fetchone()
            )
            if bet is None or hypothesis is None:
                continue
            hypothesis = self._decorate_hypothesis(conn, hypothesis)
            tags = self._merge_tags(signal["tags"], hypothesis["tags"])
            if not self._flywheel_record_matches(bet, tags, filters, latest_decisions):
                continue
            signals.append(
                {
                    "bet": self._public_bet(bet),
                    "hypothesis": self._public_hypothesis(hypothesis),
                    "kind": signal["kind"],
                    "weight": signal["weight"],
                    "source": signal["source"],
                    "notes": signal["notes"],
                    "value": signal["value"],
                    "occurred_at": signal["occurred_at"],
                    "tags": tags,
                }
            )
        return signals[:20]

    def _flywheel_failed_hypothesis(
        self,
        bet: dict[str, Any],
        hypothesis: dict[str, Any],
    ) -> dict[str, Any]:
        return {
            "bet": self._public_bet(bet),
            "hypothesis": self._public_hypothesis(hypothesis),
            "pivot_reason": hypothesis["pivot_reason"],
            "outcome": hypothesis["outcome"],
            "archived_at": hypothesis["archived_at"],
            "tags": hypothesis["tags"],
        }

    def _flywheel_playbook(
        self,
        conn: Any,
        playbook: dict[str, Any],
        application_count: int,
    ) -> dict[str, Any]:
        public = self._public_playbook(conn, playbook)
        return {
            **public,
            "application_count": application_count,
        }

    def _flywheel_applications(
        self,
        conn: Any,
        bet_by_id: dict[int, dict[str, Any]],
        filters: dict[str, str],
    ) -> list[dict[str, Any]]:
        rows = conn.execute(
            """
            SELECT *
            FROM playbook_applications
            WHERE user_id = ?
            ORDER BY applied_at DESC, id DESC
            LIMIT 50
            """,
            (self._required_user_id(),),
        ).fetchall()
        latest_decisions = self._latest_decisions_by_bet(conn)
        applications = []
        for row in rows:
            application = dict(row)
            bet = bet_by_id.get(application["bet_id"])
            hypothesis = row_to_dict(
                conn.execute(
                    "SELECT * FROM hypotheses WHERE id = ? AND user_id = ?",
                    (application["hypothesis_id"], self._required_user_id()),
                ).fetchone()
            )
            if bet is None or hypothesis is None:
                continue
            hypothesis = self._decorate_hypothesis(conn, hypothesis)
            public_application = self._public_playbook_application(conn, application)
            tags = self._merge_tags(public_application["playbook"]["tags"], hypothesis["tags"])
            if not self._flywheel_record_matches(bet, tags, filters, latest_decisions):
                continue
            applications.append(
                {
                    "bet": self._public_bet(bet),
                    "hypothesis": self._public_hypothesis(hypothesis),
                    "playbook": public_application["playbook"],
                    "notes": public_application["notes"],
                    "applied_at": public_application["applied_at"],
                    "tags": tags,
                }
            )
        return applications[:20]

    def _flywheel_assets(
        self,
        conn: Any,
        bet_by_id: dict[int, dict[str, Any]],
        filters: dict[str, str],
        latest_decisions: dict[int, dict[str, Any]],
    ) -> list[dict[str, Any]]:
        rows = conn.execute(
            """
            SELECT *
            FROM assets
            WHERE status = 'active' AND user_id = ?
            ORDER BY updated_at DESC, created_at DESC, id DESC
            LIMIT 50
            """,
            (self._required_user_id(),),
        ).fetchall()
        assets = []
        for row in rows:
            asset = self._public_asset(conn, dict(row), include_content=False)
            source_bet = self._asset_source_bet(conn, row["id"], bet_by_id)
            if source_bet is None:
                if filters.get("tag") and not self._has_tag(asset["tags"], filters["tag"]):
                    continue
                if any(key in filters for key in {"stage", "status", "decision"}):
                    continue
                assets.append(asset)
                continue
            if not self._flywheel_record_matches(
                source_bet,
                asset["tags"],
                filters,
                latest_decisions,
            ):
                continue
            assets.append(asset)
        return assets[:20]

    def _asset_source_bet(
        self,
        conn: Any,
        asset_id: int,
        bet_by_id: dict[int, dict[str, Any]],
    ) -> dict[str, Any] | None:
        direct = conn.execute(
            """
            SELECT target_id
            FROM asset_links
            WHERE asset_id = ? AND target_type = 'bet'
            LIMIT 1
            """,
            (asset_id,),
        ).fetchone()
        if direct is not None:
            return bet_by_id.get(direct["target_id"])
        linked = conn.execute(
            """
            SELECT target_type, target_id
            FROM asset_links
            WHERE asset_id = ?
            """,
            (asset_id,),
        ).fetchall()
        for row in linked:
            table = {
                "hypothesis": "hypotheses",
                "exposure": "exposures",
                "signal": "signals",
                "decision": "decisions",
                "build-log": "build_log_entries",
            }.get(row["target_type"])
            if table is None:
                continue
            source = conn.execute(
                f"SELECT bet_id FROM {table} WHERE id = ? AND user_id = ?",
                (row["target_id"], self._required_user_id()),
            ).fetchone()
            if source is not None:
                return bet_by_id.get(source["bet_id"])
        return None

    def _flywheel_tag_repeats(
        self,
        hypotheses: list[dict[str, Any]],
        playbooks: list[dict[str, Any]],
        assets: list[dict[str, Any]],
        bet_by_id: dict[int, dict[str, Any]],
    ) -> list[dict[str, Any]]:
        repeats: dict[tuple[str, str], dict[str, Any]] = {}
        related_bets: dict[tuple[str, str], dict[str, dict[str, Any]]] = defaultdict(dict)
        related_playbooks: dict[tuple[str, str], dict[str, dict[str, Any]]] = defaultdict(dict)
        related_assets: dict[tuple[str, str], dict[str, dict[str, Any]]] = defaultdict(dict)
        for hypothesis in hypotheses:
            for tag in hypothesis["tags"]:
                key = (tag["kind"], tag["slug"])
                repeats.setdefault(key, {"tag": tag, "count": 0})
                repeats[key]["count"] += 1
        for playbook in playbooks:
            for tag in playbook["tags"]:
                key = (tag["kind"], tag["slug"])
                repeats.setdefault(key, {"tag": tag, "count": 0})
                repeats[key]["count"] += 1
                related_playbooks[key][playbook["slug"]] = {
                    "slug": playbook["slug"],
                    "name": playbook["name"],
                    "is_default": playbook["is_default"],
                }
        for asset in assets:
            for tag in asset["tags"]:
                key = (tag["kind"], tag["slug"])
                repeats.setdefault(key, {"tag": tag, "count": 0})
                repeats[key]["count"] += 1
                related_assets[key][asset["slug"]] = {
                    "slug": asset["slug"],
                    "name": asset["name"],
                    "kind": asset["kind"],
                }
        for hypothesis in hypotheses:
            bet = bet_by_id[hypothesis["bet_id"]]
            for tag in hypothesis["tags"]:
                key = (tag["kind"], tag["slug"])
                related_bets[key][bet["slug"]] = self._public_bet(bet)
        items = []
        for key, item in repeats.items():
            if item["count"] < 2:
                continue
            items.append(
                {
                    "tag": item["tag"],
                    "count": item["count"],
                    "bets": list(related_bets[key].values())[:5],
                    "playbooks": list(related_playbooks[key].values())[:5],
                    "assets": list(related_assets[key].values())[:5],
                }
            )
        return sorted(items, key=lambda item: (-item["count"], item["tag"]["slug"]))[:20]

    def _flywheel_playbook_matches(
        self,
        playbook: dict[str, Any],
        filters: dict[str, str],
        latest_decisions: dict[int, dict[str, Any]],
        bet_by_id: dict[int, dict[str, Any]],
    ) -> bool:
        if filters.get("tag") and not self._has_tag(playbook["tags"], filters["tag"]):
            return False
        source_bet = playbook["source"].get("bet")
        if source_bet is None:
            return not any(key in filters for key in {"stage", "status", "decision"})
        if filters.get("stage") and source_bet["stage"] != filters["stage"]:
            return False
        if filters.get("status") and source_bet["status"] != filters["status"]:
            return False
        if filters.get("decision"):
            for decision in latest_decisions.values():
                bet = bet_by_id.get(decision["bet_id"])
                if (
                    bet
                    and decision["decision_type"] == filters["decision"]
                    and source_bet["slug"] == bet["slug"]
                ):
                    return True
            return False
        return True

    def _flywheel_record_matches(
        self,
        bet: dict[str, Any] | None,
        tags: list[dict[str, Any]],
        filters: dict[str, str],
        latest_decisions: dict[int, dict[str, Any]],
    ) -> bool:
        if bet is None:
            return False
        if filters.get("tag") and not self._has_tag(tags, filters["tag"]):
            return False
        if filters.get("stage") and bet["stage"] != filters["stage"]:
            return False
        if filters.get("status") and bet["status"] != filters["status"]:
            return False
        if filters.get("decision"):
            decision = latest_decisions.get(bet["id"])
            if decision is None or decision["decision_type"] != filters["decision"]:
                return False
        return True

    def _has_tag(self, tags: list[dict[str, Any]], slug: str) -> bool:
        return any(tag["slug"] == slug for tag in tags)

    def _merge_tags(
        self,
        first: list[dict[str, Any]],
        second: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        merged: dict[tuple[str, str], dict[str, Any]] = {}
        for tag in [*first, *second]:
            merged[(tag["kind"], tag["slug"])] = tag
        return sorted(merged.values(), key=lambda tag: (tag["kind"], tag["slug"]))

    def _public_bet(self, bet: dict[str, Any]) -> dict[str, Any]:
        return {key: bet[key] for key in ["slug", "name", "stage", "status"]}

    def _public_hypothesis(self, hypothesis: dict[str, Any]) -> dict[str, Any]:
        return {
            key: hypothesis[key]
            for key in [
                "version",
                "status",
                "audience",
                "pain",
                "price_hypothesis",
                "primary_channel",
                "pivot_reason",
                "outcome",
                "created_at",
                "archived_at",
                "tags",
            ]
        }

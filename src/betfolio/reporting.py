# mypy: disable-error-code=attr-defined
from __future__ import annotations

import json
from typing import Any

from betfolio.db import row_to_dict
from betfolio.domain_types import BUILD_FOCUSED_STAGES, ValidationResult


class ReportingMixin:
    def list_bets(self) -> list[dict[str, Any]]:
        with self.db.connect() as conn:
            rows = conn.execute("SELECT * FROM bets ORDER BY created_at DESC, id DESC").fetchall()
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

    def list_playbooks(self) -> list[dict[str, Any]]:
        with self.db.connect() as conn:
            rows = conn.execute("SELECT * FROM playbooks ORDER BY is_default DESC, name").fetchall()
            playbooks = []
            for row in rows:
                item = dict(row)
                legacy_channel_tags = json.loads(item["channel_tags"])
                legacy_audience_tags = json.loads(item["audience_tags"])
                item = self._decorate_subject(conn, item, "playbook_tags", "playbook_id")
                item["steps"] = json.loads(item["steps"])
                item["legacy_channel_tags"] = legacy_channel_tags
                item["legacy_audience_tags"] = legacy_audience_tags
                playbooks.append(item)
            return playbooks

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
        items = []
        for bet in self.list_bets():
            if bet["status"] not in {"active", "parked"}:
                continue
            hypothesis = self.get_active_hypothesis(bet["slug"])
            exposures = self.list_exposures(bet["slug"], limit=1)
            signals = self.list_signals(bet["slug"], limit=1)
            decisions = self.list_decisions(bet["slug"], limit=1)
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
            "gate": {"ok": gate.ok, "missing": gate.missing},
            "tags": hypothesis["tags"],
        }

    def _has_exposure(self, hypothesis_id: int) -> bool:
        with self.db.connect() as conn:
            row = conn.execute(
                "SELECT 1 FROM exposures WHERE hypothesis_id = ? LIMIT 1",
                (hypothesis_id,),
            ).fetchone()
        return row is not None

    def _strongest_signal(self, slug: str) -> dict[str, Any] | None:
        weights = {"high": 3, "medium": 2, "low": 1}
        signals = self.list_signals(slug, limit=20)
        if not signals:
            return None
        return sorted(signals, key=lambda signal: weights[signal["weight"]], reverse=True)[0]

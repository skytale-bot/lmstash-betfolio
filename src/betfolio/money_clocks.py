# mypy: disable-error-code=attr-defined
from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from betfolio.db import row_to_dict
from betfolio.domain_types import (
    MONEY_CLOCK_COOLING_DAYS,
    MONEY_CLOCK_FRESH_DAYS,
    MONEY_CLOCK_LIMIT,
    MONEY_SIGNAL_KINDS,
)

if TYPE_CHECKING:
    from betfolio.db import Database as DatabaseType


class MoneySignalClockMixin:
    if TYPE_CHECKING:
        db: DatabaseType

    def money_signal_clock(self, slug: str) -> dict[str, Any]:
        bet = self.get_bet(slug)
        hypothesis = self.get_active_hypothesis(slug)
        last_signal = self._latest_money_signal(bet["id"], hypothesis["id"])
        return self._money_clock_payload(bet, last_signal)

    def money_signal_clocks(self, limit: int = MONEY_CLOCK_LIMIT) -> list[dict[str, Any]]:
        clocks = []
        for bet in self.list_bets():
            if bet["status"] not in {"active", "parked"}:
                continue
            clocks.append(self.money_signal_clock(bet["slug"]))
        return sorted(
            clocks,
            key=lambda clock: (
                self._money_clock_urgency(clock["status"]),
                clock["days_since_last_money_signal"] or 9999,
                clock["bet"]["name"],
            ),
            reverse=True,
        )[:limit]

    def _latest_money_signal(
        self,
        bet_id: int,
        hypothesis_id: int,
    ) -> dict[str, Any] | None:
        placeholders = ", ".join("?" for _ in MONEY_SIGNAL_KINDS)
        params: list[Any] = [
            bet_id,
            hypothesis_id,
            *sorted(MONEY_SIGNAL_KINDS),
        ]
        with self.db.connect() as conn:
            row = conn.execute(
                f"""
                SELECT kind, weight, source, value, occurred_at
                FROM signals
                WHERE bet_id = ?
                  AND hypothesis_id = ?
                  AND kind IN ({placeholders})
                ORDER BY occurred_at DESC, id DESC
                LIMIT 1
                """,
                params,
            ).fetchone()
        return row_to_dict(row)

    def _money_clock_payload(
        self,
        bet: dict[str, Any],
        last_signal: dict[str, Any] | None,
    ) -> dict[str, Any]:
        if last_signal is None:
            return {
                "bet": self._money_clock_bet(bet),
                "status": "missing",
                "threshold_days": self._money_clock_thresholds(),
                "days_since_last_money_signal": None,
                "last_money_signal": None,
                "last_money_signal_summary": None,
                "rationale": "No active-hypothesis money signal recorded.",
                "next_action": "Ask for payment, preorder, or a paid pilot.",
            }

        days_since = self._days_since_signal(str(last_signal["occurred_at"]))
        status = self._money_clock_status(days_since)
        return {
            "bet": self._money_clock_bet(bet),
            "status": status,
            "threshold_days": self._money_clock_thresholds(),
            "days_since_last_money_signal": days_since,
            "last_money_signal": last_signal,
            "last_money_signal_summary": self._money_signal_summary(last_signal),
            "rationale": self._money_clock_rationale(status, days_since),
            "next_action": self._money_clock_next_action(status),
        }

    def _money_clock_bet(self, bet: dict[str, Any]) -> dict[str, Any]:
        return {key: bet[key] for key in ["slug", "name", "stage", "status"]}

    def _money_clock_thresholds(self) -> dict[str, int]:
        return {
            "fresh": MONEY_CLOCK_FRESH_DAYS,
            "cooling": MONEY_CLOCK_COOLING_DAYS,
        }

    def _days_since_signal(self, occurred_at: str) -> int:
        occurred = self._parse_money_clock_timestamp(occurred_at)
        delta = datetime.now(UTC) - occurred
        return max(delta.days, 0)

    def _parse_money_clock_timestamp(self, value: str) -> datetime:
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return datetime.now(UTC)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=UTC)
        return parsed.astimezone(UTC)

    def _money_clock_status(self, days_since: int) -> str:
        if days_since <= MONEY_CLOCK_FRESH_DAYS:
            return "fresh"
        if days_since <= MONEY_CLOCK_COOLING_DAYS:
            return "cooling"
        return "stale"

    def _money_clock_rationale(self, status: str, days_since: int) -> str:
        if status == "fresh":
            return f"Last money signal was {days_since} days ago."
        if status == "cooling":
            return f"Money signal is cooling after {days_since} days."
        return f"Money signal is stale after {days_since} days."

    def _money_clock_next_action(self, status: str) -> str:
        if status == "fresh":
            return "Follow up and look for the next repeatable paid signal."
        if status == "cooling":
            return "Follow up or run a sharper pricing test."
        return "Seek paid proof this week or make an iterate, park, or kill decision."

    def _money_signal_summary(self, signal: dict[str, Any]) -> str:
        parts = [str(signal["kind"])]
        if signal.get("value"):
            parts.append(str(signal["value"]))
        if signal.get("source"):
            parts.append(f"from {signal['source']}")
        return " ".join(parts)

    def _money_clock_urgency(self, status: str) -> int:
        return {
            "missing": 4,
            "stale": 3,
            "cooling": 2,
            "fresh": 1,
        }.get(status, 0)

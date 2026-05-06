# mypy: disable-error-code=attr-defined
from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any

from betfolio.db import row_to_dict
from betfolio.domain_types import (
    BUILD_RATIO_WARNING_MINUTES,
    BUILD_RATIO_WARNING_MINUTES_PER_EXPOSURE,
    BUILD_RATIO_WINDOW_DAYS,
    now_iso,
)
from betfolio.errors import BetfolioError, NotFoundError, ValidationError

if TYPE_CHECKING:
    from betfolio.db import Database as DatabaseType


class BuildSessionMixin:
    if TYPE_CHECKING:
        db: DatabaseType

    def log_build_session(
        self,
        slug: str,
        minutes: int | str,
        summary: str,
        notes: str = "",
        occurred_at: str | None = None,
    ) -> dict[str, Any]:
        bet = self.get_bet(slug)
        minutes_value = self._build_session_minutes(minutes)
        summary_value = summary.strip()
        if not summary_value:
            raise ValidationError("Build session summary is required.", ["summary"])
        occurred = self._build_session_timestamp(occurred_at)
        with self.db.connect() as conn:
            hypothesis = row_to_dict(self._active_hypothesis_row(conn, bet["id"]))
            if hypothesis is None:
                raise NotFoundError(f"Active hypothesis not found for bet: {slug}")
            cursor = conn.execute(
                """
                INSERT INTO build_sessions (
                    user_id, bet_id, hypothesis_id, minutes, summary, notes, occurred_at,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    self._required_user_id(),
                    bet["id"],
                    hypothesis["id"],
                    minutes_value,
                    summary_value,
                    notes.strip(),
                    occurred,
                    now_iso(),
                ),
            )
            session_id = cursor.lastrowid
            if session_id is None:
                raise BetfolioError("Failed to log build session.")
        return {
            "bet": self.get_bet(slug),
            "build_session": self.list_build_sessions(slug, limit=1)[0],
            "build_marketing_ratio": self.build_marketing_ratio(slug),
        }

    def list_build_sessions(
        self,
        slug: str,
        limit: int = 20,
        active_only: bool = False,
    ) -> list[dict[str, Any]]:
        bet = self.get_bet(slug)
        params: list[Any] = [bet["id"], self._required_user_id()]
        where = "bet_id = ? AND user_id = ?"
        if active_only:
            hypothesis = self.get_active_hypothesis(slug)
            where += " AND hypothesis_id = ?"
            params.append(hypothesis["id"])
        params.append(limit)
        with self.db.connect() as conn:
            rows = conn.execute(
                f"""
                SELECT * FROM build_sessions
                WHERE {where}
                ORDER BY occurred_at DESC, id DESC
                LIMIT ?
                """,
                params,
            ).fetchall()
        return [dict(row) for row in rows]

    def build_marketing_ratio(
        self, slug: str, window_days: int = BUILD_RATIO_WINDOW_DAYS
    ) -> dict[str, Any]:
        bet = self.get_bet(slug)
        hypothesis = self.get_active_hypothesis(slug)
        with self.db.connect() as conn:
            build_rows = [
                dict(row)
                for row in conn.execute(
                    """
                    SELECT minutes, occurred_at FROM build_sessions
                    WHERE bet_id = ? AND hypothesis_id = ? AND user_id = ?
                    """,
                    (bet["id"], hypothesis["id"], self._required_user_id()),
                ).fetchall()
            ]
            exposure_rows = [
                dict(row)
                for row in conn.execute(
                    """
                    SELECT occurred_at FROM exposures
                    WHERE bet_id = ? AND hypothesis_id = ? AND user_id = ?
                    """,
                    (bet["id"], hypothesis["id"], self._required_user_id()),
                ).fetchall()
            ]
        cutoff = datetime.now(UTC) - timedelta(days=window_days)
        recent_build_minutes = sum(
            int(row["minutes"])
            for row in build_rows
            if self._timestamp_in_window(str(row["occurred_at"]), cutoff)
        )
        recent_exposure_count = sum(
            1 for row in exposure_rows if self._timestamp_in_window(str(row["occurred_at"]), cutoff)
        )
        minutes_per_exposure = (
            round(recent_build_minutes / recent_exposure_count, 1)
            if recent_exposure_count
            else None
        )
        status = "ok"
        if (recent_exposure_count == 0 and recent_build_minutes >= BUILD_RATIO_WARNING_MINUTES) or (
            minutes_per_exposure is not None
            and minutes_per_exposure > BUILD_RATIO_WARNING_MINUTES_PER_EXPOSURE
        ):
            status = "warning"
        reason = self._build_marketing_ratio_reason(
            status,
            recent_build_minutes,
            recent_exposure_count,
            minutes_per_exposure,
            window_days,
        )
        return {
            "status": status,
            "reason": reason,
            "recent_build_minutes": recent_build_minutes,
            "recent_exposure_count": recent_exposure_count,
            "minutes_per_exposure": minutes_per_exposure,
            "window_days": window_days,
        }

    def _build_session_minutes(self, value: int | str) -> int:
        try:
            minutes = int(str(value).strip())
        except ValueError as exc:
            raise ValidationError("Build session minutes must be positive.", ["minutes"]) from exc
        if minutes <= 0:
            raise ValidationError("Build session minutes must be positive.", ["minutes"])
        return minutes

    def _build_session_timestamp(self, value: str | None) -> str:
        if value in {None, ""}:
            return now_iso()
        timestamp = str(value).strip()
        self._parse_timestamp(timestamp)
        return timestamp

    def _timestamp_in_window(self, value: str, cutoff: datetime) -> bool:
        try:
            return self._parse_timestamp(value) >= cutoff
        except ValidationError:
            return False

    def _parse_timestamp(self, value: str) -> datetime:
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValidationError("Build session timestamp is invalid.", ["occurred_at"]) from exc
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=UTC)
        return parsed.astimezone(UTC)

    def _build_marketing_ratio_reason(
        self,
        status: str,
        build_minutes: int,
        exposure_count: int,
        minutes_per_exposure: float | None,
        window_days: int,
    ) -> str:
        if build_minutes == 0:
            return f"No build sessions logged in the last {window_days} days."
        if status == "warning" and exposure_count == 0:
            return f"{build_minutes} build minutes and 0 exposures in the last {window_days} days."
        if status == "warning":
            return (
                f"{build_minutes} build minutes across {exposure_count} exposures "
                f"({minutes_per_exposure} minutes per exposure)."
            )
        if exposure_count == 0:
            return f"{build_minutes} build minutes logged; add exposure before more build."
        return (
            f"{build_minutes} build minutes across {exposure_count} exposures "
            f"in the last {window_days} days."
        )

"""Data preparation service for local Canvas/SVG performance charts."""

from __future__ import annotations

import datetime as dt
from typing import Any

from app.extensions import db
from app.models import Game, GameScore, GameStatistic
from app.models.user import utcnow


class ChartService:
    """Aggregates 14-day XP velocity and per-game accuracy/win-rate chart data."""

    @staticmethod
    def user_xp_timeseries(user_id: int, days: int = 14) -> dict[str, Any]:
        today = utcnow().date()
        start_day = today - dt.timedelta(days=days - 1)
        start_dt = dt.datetime.combine(start_day, dt.time.min)

        rows = (
            GameScore.query.filter(
                GameScore.user_id == user_id,
                GameScore.created_at >= start_dt,
            )
            .order_by(GameScore.created_at.asc())
            .all()
        )

        day_totals: dict[str, int] = {
            (start_day + dt.timedelta(days=i)).isoformat(): 0 for i in range(days)
        }
        for score in rows:
            key = score.created_at.date().isoformat()
            if key in day_totals:
                day_totals[key] += int(score.xp_earned)

        labels = [k[5:] for k in day_totals]
        values = list(day_totals.values())
        return {"labels": labels, "values": values}

    @staticmethod
    def user_game_breakdown(user_id: int) -> list[dict[str, Any]]:
        rows = (
            db.session.query(GameStatistic, Game)
            .join(Game, Game.id == GameStatistic.game_id)
            .filter(GameStatistic.user_id == user_id)
            .order_by(Game.sort_order.asc())
            .all()
        )
        return [
            {
                "name": g.name,
                "played": st.games_played,
                "won": st.games_won,
                "win_rate": round((st.games_won / st.games_played) * 100.0, 1)
                if st.games_played > 0
                else 0.0,
                "best_score": st.best_score,
                "avg_accuracy": st.average_accuracy,
            }
            for st, g in rows
        ]

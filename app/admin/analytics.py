"""Admin analytics queries for WordVerse.

All calculations use first-party SQLite/SQLAlchemy data; no external analytics
provider or API key is required.
"""
from __future__ import annotations

import datetime as dt
from typing import Any

from sqlalchemy import func

from app.extensions import db
from app.models import Game, GameScore, User, UserProfile, Word
from app.models.user import utcnow


class AdminAnalyticsService:
    """Build date-bounded, privacy-conscious reports for administrators."""

    ALLOWED_PERIODS = {7, 14, 30, 90, 365}

    @classmethod
    def overview(cls, days: int = 30) -> dict[str, Any]:
        days = days if days in cls.ALLOWED_PERIODS else 30
        today = utcnow().date()
        start = today - dt.timedelta(days=days - 1)
        start_dt = dt.datetime.combine(start, dt.time.min)

        score_query = GameScore.query.filter(GameScore.created_at >= start_dt)
        total_plays = score_query.count()
        total_wins = score_query.filter(GameScore.won.is_(True)).count()
        active_players = db.session.query(func.count(func.distinct(GameScore.user_id))).filter(
            GameScore.created_at >= start_dt
        ).scalar() or 0
        new_users = User.query.filter(User.created_at >= start_dt, User.is_guest.is_(False)).count()
        avg_score = db.session.query(func.avg(GameScore.score)).filter(
            GameScore.created_at >= start_dt
        ).scalar()
        avg_accuracy = db.session.query(func.avg(GameScore.accuracy)).filter(
            GameScore.created_at >= start_dt
        ).scalar()

        daily_rows = db.session.query(
            func.date(GameScore.created_at).label("day"),
            func.count(GameScore.id).label("plays"),
            func.coalesce(func.sum(GameScore.xp_earned), 0).label("xp"),
            func.count(func.distinct(GameScore.user_id)).label("players"),
        ).filter(GameScore.created_at >= start_dt).group_by(
            func.date(GameScore.created_at)
        ).order_by(func.date(GameScore.created_at)).all()
        daily_map = {str(row.day): row for row in daily_rows}
        labels, plays, xp, players = [], [], [], []
        for offset in range(days):
            day = start + dt.timedelta(days=offset)
            row = daily_map.get(day.isoformat())
            labels.append(day.strftime("%d %b"))
            plays.append(int(row.plays) if row else 0)
            xp.append(int(row.xp) if row else 0)
            players.append(int(row.players) if row else 0)

        game_rows = db.session.query(
            Game.name, Game.slug,
            func.count(GameScore.id).label("plays"),
            func.coalesce(func.sum(db.case((GameScore.won.is_(True), 1), else_=0)), 0).label("wins"),
            func.coalesce(func.avg(GameScore.score), 0).label("avg_score"),
            func.coalesce(func.avg(GameScore.accuracy), 0).label("avg_accuracy"),
            func.coalesce(func.avg(GameScore.duration_seconds), 0).label("avg_duration"),
        ).outerjoin(
            GameScore,
            (GameScore.game_id == Game.id) & (GameScore.created_at >= start_dt),
        ).group_by(Game.id).order_by(func.count(GameScore.id).desc(), Game.name.asc()).all()

        difficulty_rows = db.session.query(
            GameScore.difficulty, func.count(GameScore.id).label("plays"),
            func.coalesce(func.avg(GameScore.score), 0).label("avg_score"),
        ).filter(GameScore.created_at >= start_dt).group_by(GameScore.difficulty).all()

        top_players = db.session.query(
            User.username,
            func.count(GameScore.id).label("plays"),
            func.coalesce(func.sum(GameScore.xp_earned), 0).label("xp"),
            func.coalesce(func.avg(GameScore.accuracy), 0).label("accuracy"),
        ).join(GameScore, GameScore.user_id == User.id).filter(
            GameScore.created_at >= start_dt, User.is_guest.is_(False)
        ).group_by(User.id).order_by(func.sum(GameScore.xp_earned).desc()).limit(10).all()

        registrations = User.query.filter(
            User.created_at >= start_dt, User.is_guest.is_(False)
        ).count()
        total_words = Word.query.filter_by(is_active=True).count()
        return {
            "days": days, "start_date": start.isoformat(), "end_date": today.isoformat(),
            "plays": total_plays, "wins": total_wins, "active_players": int(active_players),
            "new_users": registrations, "avg_score": round(float(avg_score or 0), 1),
            "avg_accuracy": round(float(avg_accuracy or 0), 1),
            "win_rate": round(total_wins * 100 / total_plays, 1) if total_plays else 0.0,
            "total_words": total_words,
            "series": {"labels": labels, "plays": plays, "xp": xp, "players": players},
            "games": [
                {"name": r.name, "slug": r.slug, "plays": int(r.plays), "wins": int(r.wins),
                 "avg_score": round(float(r.avg_score or 0), 1),
                 "avg_accuracy": round(float(r.avg_accuracy or 0), 1),
                 "avg_duration": round(float(r.avg_duration or 0), 1)}
                for r in game_rows
            ],
            "difficulties": [
                {"name": r.difficulty, "plays": int(r.plays), "avg_score": round(float(r.avg_score or 0), 1)}
                for r in difficulty_rows
            ],
            "top_players": [
                {"username": r.username, "plays": int(r.plays), "xp": int(r.xp),
                 "accuracy": round(float(r.accuracy or 0), 1)}
                for r in top_players
            ],
        }

    @staticmethod
    def audit_summary(days: int = 30) -> dict[str, Any]:
        cutoff = utcnow() - dt.timedelta(days=days)
        from app.models import AdminLog
        rows = db.session.query(
            AdminLog.action, func.count(AdminLog.id).label("total")
        ).filter(AdminLog.created_at >= cutoff).group_by(
            AdminLog.action
        ).order_by(func.count(AdminLog.id).desc()).all()
        return {"total": sum(int(r.total) for r in rows),
                "actions": [{"action": r.action, "total": int(r.total)} for r in rows]}

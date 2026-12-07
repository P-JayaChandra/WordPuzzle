"""SQLite-powered leaderboard ranking and friends comparison service."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

from app.extensions import db
from app.models import (
    Friendship,
    GameScore,
    Leaderboard,
    User,
    UserProfile,
    UserStreak,
)
from app.models.user import utcnow


@dataclass(frozen=True)
class LeaderboardRow:
    rank: int
    user_id: int
    username: str
    display_name: str
    avatar_key: str
    level: int
    rank_title: str
    xp: int
    games_played: int
    victories: int
    win_percentage: float
    longest_streak: int
    period_score: int
    metric_display: str


class LeaderboardService:
    """Computes global, weekly, monthly, and friends leaderboards via SQLite queries."""

    VALID_PERIODS = ("global", "weekly", "monthly", "friends")
    VALID_METRICS = ("xp", "score", "win_rate", "streak")

    @staticmethod
    def _friend_ids_for(user_id: int) -> set[int]:
        rows = Friendship.query.filter(
            Friendship.status == "accepted",
            db.or_(Friendship.user_id == user_id, Friendship.friend_id == user_id),
        ).all()
        ids = {user_id}
        for row in rows:
            ids.add(row.user_id)
            ids.add(row.friend_id)
        return ids

    @classmethod
    def query_rankings(
        cls,
        period: str = "global",
        metric: str = "xp",
        current_user_id: int | None = None,
        limit: int = 50,
    ) -> list[LeaderboardRow]:
        """Run normalized SQLite queries across users, profiles, streaks, and scores."""
        period = period if period in cls.VALID_PERIODS else "global"
        metric = metric if metric in cls.VALID_METRICS else "xp"

        now = utcnow()
        cutoff: dt.datetime | None = None
        if period == "weekly":
            cutoff = now - dt.timedelta(days=7)
        elif period == "monthly":
            cutoff = now - dt.timedelta(days=30)

        friend_ids: set[int] | None = None
        if period == "friends" and current_user_id is not None:
            friend_ids = cls._friend_ids_for(current_user_id)

        # Period score & wins subquery when filtering by weekly/monthly
        score_query = db.session.query(
            GameScore.user_id.label("uid"),
            db.func.coalesce(db.func.sum(GameScore.score), 0).label("p_score"),
            db.func.coalesce(db.func.sum(GameScore.xp_earned), 0).label("p_xp"),
            db.func.count(GameScore.id).label("p_games"),
            db.func.coalesce(
                db.func.sum(db.case((GameScore.won.is_(True), 1), else_=0)), 0
            ).label("p_wins"),
        )
        if cutoff is not None:
            score_query = score_query.filter(GameScore.created_at >= cutoff)
        score_sub = score_query.group_by(GameScore.user_id).subquery()

        query = (
            db.session.query(
                User,
                UserProfile,
                UserStreak,
                db.func.coalesce(score_sub.c.p_score, 0).label("p_score"),
                db.func.coalesce(score_sub.c.p_xp, 0).label("p_xp"),
                db.func.coalesce(score_sub.c.p_games, 0).label("p_games"),
                db.func.coalesce(score_sub.c.p_wins, 0).label("p_wins"),
            )
            .join(UserProfile, UserProfile.user_id == User.id)
            .outerjoin(UserStreak, UserStreak.user_id == User.id)
            .outerjoin(score_sub, score_sub.c.uid == User.id)
            .filter(User.is_active_account.is_(True), User.is_guest.is_(False))
        )

        if friend_ids is not None:
            query = query.filter(User.id.in_(list(friend_ids)))

        records = query.all()
        computed: list[tuple[float, LeaderboardRow]] = []

        for user, profile, streak, p_score, p_xp, p_games, p_wins in records:
            games_count = int(p_games if cutoff is not None else profile.total_games_played)
            wins_count = int(p_wins if cutoff is not None else profile.total_victories)
            win_pct = round((wins_count / games_count) * 100.0, 1) if games_count > 0 else 0.0
            longest_streak = streak.longest_daily_streak if streak else 0
            xp_val = int(p_xp if cutoff is not None else profile.xp)
            score_val = int(p_score if cutoff is not None else profile.total_score)

            if metric == "score":
                sort_val = float(score_val)
                display = f"{score_val:,} pts"
            elif metric == "win_rate":
                # Require at least 1 game so 0-game players do not outrank active players
                sort_val = win_pct if games_count > 0 else -1.0
                display = f"{win_pct:.1f}%"
            elif metric == "streak":
                sort_val = float(longest_streak)
                display = f"{longest_streak} days"
            else:
                sort_val = float(xp_val)
                display = f"{xp_val:,} XP"

            row = LeaderboardRow(
                rank=0,
                user_id=user.id,
                username=user.username,
                display_name=profile.display_name,
                avatar_key=profile.avatar_key,
                level=profile.level,
                rank_title=profile.rank_title,
                xp=xp_val,
                games_played=games_count,
                victories=wins_count,
                win_percentage=win_pct,
                longest_streak=longest_streak,
                period_score=score_val,
                metric_display=display,
            )
            computed.append((sort_val, row))

        computed.sort(key=lambda item: (-item[0], -item[1].xp, item[1].username.lower()))
        ranked: list[LeaderboardRow] = []
        for idx, (_, row) in enumerate(computed[:limit], start=1):
            ranked.append(
                LeaderboardRow(
                    rank=idx,
                    user_id=row.user_id,
                    username=row.username,
                    display_name=row.display_name,
                    avatar_key=row.avatar_key,
                    level=row.level,
                    rank_title=row.rank_title,
                    xp=row.xp,
                    games_played=row.games_played,
                    victories=row.victories,
                    win_percentage=row.win_percentage,
                    longest_streak=row.longest_streak,
                    period_score=row.period_score,
                    metric_display=row.metric_display,
                )
            )
        return ranked

    @classmethod
    def refresh_snapshot(cls, period: str = "global", metric: str = "xp") -> int:
        """Persist materialized leaderboard snapshot rows into the Leaderboards table."""
        rows = cls.query_rankings(period=period, metric=metric, limit=100)
        Leaderboard.query.filter_by(period=period, metric=metric).delete()
        now = utcnow()
        for r in rows:
            val = (
                float(r.period_score)
                if metric == "score"
                else (
                    float(r.win_percentage)
                    if metric == "win_rate"
                    else (float(r.longest_streak) if metric == "streak" else float(r.xp))
                )
            )
            db.session.add(
                Leaderboard(
                    period=period,
                    metric=metric,
                    user_id=r.user_id,
                    rank_position=r.rank,
                    metric_value=val,
                    computed_at=now,
                )
            )
        db.session.commit()
        return len(rows)

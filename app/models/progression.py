"""Achievements, streaks, daily challenges, and leaderboard snapshot models."""

from __future__ import annotations

from sqlalchemy import CheckConstraint, Index, UniqueConstraint

from app.extensions import db
from app.models.user import utcnow


class Achievement(db.Model):
    """Catalog of earnable WordVerse badges and milestones."""

    __tablename__ = "achievements"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(60), unique=True, nullable=False, index=True)
    name = db.Column(db.String(80), nullable=False)
    description = db.Column(db.String(250), nullable=False)
    category = db.Column(db.String(40), nullable=False, default="general")
    icon = db.Column(db.String(40), nullable=False, default="bi-trophy-fill")
    tier = db.Column(db.String(20), nullable=False, default="bronze")
    xp_reward = db.Column(db.Integer, nullable=False, default=100)
    criteria_type = db.Column(db.String(40), nullable=False)
    criteria_value = db.Column(db.Integer, nullable=False, default=1)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    __table_args__ = (
        CheckConstraint(
            "tier IN ('bronze', 'silver', 'gold', 'platinum', 'obsidian')",
            name="ck_achievement_tier",
        ),
    )

    unlocks = db.relationship(
        "UserAchievement",
        back_populates="achievement",
        cascade="all, delete-orphan",
    )


class UserAchievement(db.Model):
    """Join table tracking unlocked achievements per user."""

    __tablename__ = "user_achievements"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    achievement_id = db.Column(
        db.Integer,
        db.ForeignKey("achievements.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    unlocked_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    __table_args__ = (
        UniqueConstraint("user_id", "achievement_id", name="uq_user_achievement"),
    )

    user = db.relationship("User", back_populates="user_achievements")
    achievement = db.relationship("Achievement", back_populates="unlocks")


class DailyChallenge(db.Model):
    """Deterministic daily or weekly challenge schedule stored in SQLite."""

    __tablename__ = "daily_challenges"

    id = db.Column(db.Integer, primary_key=True)
    challenge_date = db.Column(db.Date, nullable=False, index=True)
    challenge_type = db.Column(db.String(20), nullable=False, default="daily")
    game_id = db.Column(
        db.Integer,
        db.ForeignKey("games.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    difficulty = db.Column(db.String(20), nullable=False, default="intermediate")
    seed_payload_json = db.Column(db.Text, nullable=False, default="{}")
    bonus_xp = db.Column(db.Integer, nullable=False, default=75)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    __table_args__ = (
        UniqueConstraint(
            "challenge_date", "challenge_type", "game_id", name="uq_daily_challenge_slot"
        ),
        CheckConstraint("challenge_type IN ('daily', 'weekly')", name="ck_challenge_type"),
    )

    game = db.relationship("Game", back_populates="daily_challenges")


class UserStreak(db.Model):
    """Daily & weekly streak tracking per user."""

    __tablename__ = "user_streaks"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    current_daily_streak = db.Column(db.Integer, nullable=False, default=0)
    longest_daily_streak = db.Column(db.Integer, nullable=False, default=0)
    current_weekly_streak = db.Column(db.Integer, nullable=False, default=0)
    longest_weekly_streak = db.Column(db.Integer, nullable=False, default=0)
    last_activity_date = db.Column(db.Date, nullable=True)
    last_weekly_key = db.Column(db.String(16), nullable=True)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    user = db.relationship("User", back_populates="streak")


class Leaderboard(db.Model):
    """Materialized leaderboard rankings refreshed via SQLite queries."""

    __tablename__ = "leaderboards"

    id = db.Column(db.Integer, primary_key=True)
    period = db.Column(db.String(20), nullable=False, index=True)
    metric = db.Column(db.String(30), nullable=False, index=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    rank_position = db.Column(db.Integer, nullable=False)
    metric_value = db.Column(db.Float, nullable=False, default=0.0)
    computed_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    __table_args__ = (
        UniqueConstraint("period", "metric", "user_id", name="uq_leaderboard_slot"),
        Index("ix_leaderboard_query", "period", "metric", "rank_position"),
    )

    user = db.relationship("User", back_populates="leaderboard_entries")

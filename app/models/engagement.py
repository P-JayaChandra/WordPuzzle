"""Engagement models: Daily Quests, Local Pass-and-Play Duels, and User Notifications."""

from __future__ import annotations

from sqlalchemy import CheckConstraint, UniqueConstraint

from app.extensions import db
from app.models.user import utcnow


class QuestDefinition(db.Model):
    """Catalog of repeatable daily and weekly missions."""

    __tablename__ = "quest_definitions"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(60), unique=True, nullable=False, index=True)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(250), nullable=False)
    cadence = db.Column(db.String(20), nullable=False, default="daily")
    event_type = db.Column(db.String(40), nullable=False)
    target_game_slug = db.Column(db.String(40), nullable=True)
    target_count = db.Column(db.Integer, nullable=False, default=1)
    xp_reward = db.Column(db.Integer, nullable=False, default=100)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    __table_args__ = (
        CheckConstraint("cadence IN ('daily', 'weekly')", name="ck_quest_cadence"),
        CheckConstraint("target_count >= 1", name="ck_quest_target_min"),
    )


class UserQuestProgress(db.Model):
    """Per-user quest progress for a specific date or ISO week key."""

    __tablename__ = "user_quest_progress"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    quest_id = db.Column(
        db.Integer,
        db.ForeignKey("quest_definitions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    period_key = db.Column(db.String(20), nullable=False, index=True)
    progress = db.Column(db.Integer, nullable=False, default=0)
    completed = db.Column(db.Boolean, nullable=False, default=False)
    claimed = db.Column(db.Boolean, nullable=False, default=False)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    __table_args__ = (
        UniqueConstraint("user_id", "quest_id", "period_key", name="uq_user_quest_period"),
    )

    quest = db.relationship("QuestDefinition")


class LocalDuel(db.Model):
    """Offline pass-and-play two-player match on the same device."""

    __tablename__ = "local_duels"

    id = db.Column(db.Integer, primary_key=True)
    duel_code = db.Column(db.String(32), unique=True, nullable=False, index=True)
    host_user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    player1_name = db.Column(db.String(50), nullable=False)
    player2_name = db.Column(db.String(50), nullable=False)
    game_slug = db.Column(db.String(40), nullable=False)
    difficulty = db.Column(db.String(20), nullable=False, default="intermediate")
    seed_value = db.Column(db.Integer, nullable=False)
    player1_score = db.Column(db.Integer, nullable=False, default=0)
    player2_score = db.Column(db.Integer, nullable=False, default=0)
    player1_time = db.Column(db.Integer, nullable=False, default=0)
    player2_time = db.Column(db.Integer, nullable=False, default=0)
    current_turn = db.Column(db.Integer, nullable=False, default=1)
    status = db.Column(db.String(20), nullable=False, default="active")
    winner_name = db.Column(db.String(50), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    __table_args__ = (
        CheckConstraint("current_turn IN (1, 2)", name="ck_duel_turn"),
        CheckConstraint("status IN ('active', 'completed')", name="ck_duel_status"),
    )


class UserNotification(db.Model):
    """Persistent in-app notification center entries."""

    __tablename__ = "user_notifications"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    category = db.Column(db.String(30), nullable=False, default="info")
    title = db.Column(db.String(120), nullable=False)
    body = db.Column(db.String(300), nullable=False)
    is_read = db.Column(db.Boolean, nullable=False, default=False, index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)

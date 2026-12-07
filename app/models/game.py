"""Game catalog, active sessions, scores, and aggregated game statistics models."""

from __future__ import annotations

from sqlalchemy import CheckConstraint, Index

from app.extensions import db
from app.models.user import utcnow


class Game(db.Model):
    """Metadata registry for the 8 WordVerse game modes."""

    __tablename__ = "games"

    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(40), unique=True, nullable=False, index=True)
    name = db.Column(db.String(80), nullable=False)
    tagline = db.Column(db.String(160), nullable=False, default="")
    description = db.Column(db.Text, nullable=False, default="")
    instructions = db.Column(db.Text, nullable=False, default="")
    icon = db.Column(db.String(40), nullable=False, default="bi-grid-3x3-gap")
    accent_color = db.Column(db.String(20), nullable=False, default="#7c3aed")
    base_xp = db.Column(db.Integer, nullable=False, default=50)
    supports_daily = db.Column(db.Boolean, nullable=False, default=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    sort_order = db.Column(db.Integer, nullable=False, default=1)

    sessions = db.relationship("GameSession", back_populates="game", cascade="all, delete-orphan")
    scores = db.relationship("GameScore", back_populates="game", cascade="all, delete-orphan")
    statistics = db.relationship("GameStatistic", back_populates="game", cascade="all, delete-orphan")
    daily_challenges = db.relationship("DailyChallenge", back_populates="game", cascade="all, delete-orphan")


class GameSession(db.Model):
    """Persistent state for an in-progress, paused, or completed puzzle round."""

    __tablename__ = "game_sessions"

    id = db.Column(db.Integer, primary_key=True)
    session_token = db.Column(db.String(64), unique=True, nullable=False, index=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    game_id = db.Column(
        db.Integer,
        db.ForeignKey("games.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    mode = db.Column(db.String(24), nullable=False, default="practice")
    difficulty = db.Column(db.String(20), nullable=False, default="intermediate")
    status = db.Column(db.String(20), nullable=False, default="active", index=True)
    state_json = db.Column(db.Text, nullable=False, default="{}")
    hints_used = db.Column(db.Integer, nullable=False, default=0)
    attempts_made = db.Column(db.Integer, nullable=False, default=0)
    elapsed_seconds = db.Column(db.Integer, nullable=False, default=0)
    time_limit_seconds = db.Column(db.Integer, nullable=False, default=300)
    challenge_date = db.Column(db.Date, nullable=True, index=True)
    seed_words_json = db.Column(db.Text, nullable=False, default="[]")
    started_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    paused_at = db.Column(db.DateTime, nullable=True)
    completed_at = db.Column(db.DateTime, nullable=True)

    __table_args__ = (
        CheckConstraint("mode IN ('practice', 'daily', 'weekly', 'timed')", name="ck_session_mode"),
        CheckConstraint(
            "difficulty IN ('beginner', 'intermediate', 'advanced', 'expert')",
            name="ck_session_difficulty",
        ),
        CheckConstraint(
            "status IN ('active', 'paused', 'won', 'lost', 'abandoned')",
            name="ck_session_status",
        ),
        Index("ix_game_sessions_user_recent", "user_id", "started_at"),
    )

    user = db.relationship("User", back_populates="sessions")
    game = db.relationship("Game", back_populates="sessions")
    score_record = db.relationship("GameScore", back_populates="session", uselist=False)


class GameScore(db.Model):
    """Completed game outcome, score, XP earned, accuracy, and timing."""

    __tablename__ = "game_scores"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    game_id = db.Column(
        db.Integer,
        db.ForeignKey("games.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    session_id = db.Column(
        db.Integer,
        db.ForeignKey("game_sessions.id", ondelete="SET NULL"),
        unique=True,
        nullable=True,
    )
    difficulty = db.Column(db.String(20), nullable=False, default="intermediate")
    mode = db.Column(db.String(24), nullable=False, default="practice")
    score = db.Column(db.Integer, nullable=False, default=0, index=True)
    xp_earned = db.Column(db.Integer, nullable=False, default=0)
    won = db.Column(db.Boolean, nullable=False, default=False, index=True)
    accuracy = db.Column(db.Float, nullable=False, default=0.0)
    duration_seconds = db.Column(db.Integer, nullable=False, default=0)
    hints_used = db.Column(db.Integer, nullable=False, default=0)
    streak_count = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)

    __table_args__ = (
        CheckConstraint("score >= 0", name="ck_score_non_neg"),
        CheckConstraint("xp_earned >= 0", name="ck_xp_non_neg"),
        Index("ix_game_scores_leaderboard", "game_id", "created_at", "score"),
    )

    user = db.relationship("User", back_populates="scores")
    game = db.relationship("Game", back_populates="scores")
    session = db.relationship("GameSession", back_populates="score_record")


class GameStatistic(db.Model):
    """Per-user per-game aggregated statistics and personal bests."""

    __tablename__ = "game_statistics"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    game_id = db.Column(
        db.Integer,
        db.ForeignKey("games.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    games_played = db.Column(db.Integer, nullable=False, default=0)
    games_won = db.Column(db.Integer, nullable=False, default=0)
    best_score = db.Column(db.Integer, nullable=False, default=0)
    fastest_win_seconds = db.Column(db.Integer, nullable=True)
    total_score = db.Column(db.Integer, nullable=False, default=0)
    average_accuracy = db.Column(db.Float, nullable=False, default=0.0)
    current_win_streak = db.Column(db.Integer, nullable=False, default=0)
    best_win_streak = db.Column(db.Integer, nullable=False, default=0)
    last_played_at = db.Column(db.DateTime, nullable=True)

    __table_args__ = (
        db.UniqueConstraint("user_id", "game_id", name="uq_game_stat_user_game"),
    )

    game = db.relationship("Game", back_populates="statistics")

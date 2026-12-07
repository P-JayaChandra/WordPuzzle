"""User, profile, settings, friendship, and rate-limit models."""

from __future__ import annotations

from datetime import datetime, timezone
from flask_login import UserMixin
from sqlalchemy import CheckConstraint, Index, UniqueConstraint
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db


def utcnow() -> datetime:
    """Return timezone-naive UTC timestamp compatible with SQLite."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(UserMixin, db.Model):
    """Core user account table supporting registered, admin, and guest accounts."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(40), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="player", index=True)
    is_active_account = db.Column(db.Boolean, nullable=False, default=True)
    is_guest = db.Column(db.Boolean, nullable=False, default=False, index=True)

    # Local security questions (no external API/email needed for password reset)
    security_question_1 = db.Column(db.String(200), nullable=False, default="")
    security_answer_1_hash = db.Column(db.String(256), nullable=False, default="")
    security_question_2 = db.Column(db.String(200), nullable=False, default="")
    security_answer_2_hash = db.Column(db.String(256), nullable=False, default="")

    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)
    last_login_at = db.Column(db.DateTime, nullable=True)

    __table_args__ = (
        CheckConstraint("role IN ('player', 'admin', 'moderator', 'guest')", name="ck_users_role"),
    )

    profile = db.relationship(
        "UserProfile",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    settings = db.relationship(
        "UserSetting",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    streak = db.relationship(
        "UserStreak",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    sessions = db.relationship(
        "GameSession",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    scores = db.relationship(
        "GameScore",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    user_achievements = db.relationship(
        "UserAchievement",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    leaderboard_entries = db.relationship(
        "Leaderboard",
        back_populates="user",
        cascade="all, delete-orphan",
    )

    @property
    def is_active(self) -> bool:
        return bool(self.is_active_account)

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"

    def set_password(self, raw_password: str) -> None:
        """Hash and store the user password using Werkzeug PBKDF2/scrypt."""
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        """Verify a candidate password against the stored hash."""
        return check_password_hash(self.password_hash, raw_password)

    def set_security_answers(
        self,
        q1: str,
        a1: str,
        q2: str = "",
        a2: str = "",
    ) -> None:
        """Store normalized security questions and hashed answers."""
        self.security_question_1 = q1.strip()
        self.security_answer_1_hash = generate_password_hash(a1.strip().lower())
        self.security_question_2 = q2.strip()
        self.security_answer_2_hash = (
            generate_password_hash(a2.strip().lower()) if a2.strip() else ""
        )

    def verify_security_answer(self, question_index: int, answer: str) -> bool:
        """Verify answer 1 or 2 case-insensitively."""
        cleaned = answer.strip().lower()
        if not cleaned:
            return False
        if question_index == 1 and self.security_answer_1_hash:
            return check_password_hash(self.security_answer_1_hash, cleaned)
        if question_index == 2 and self.security_answer_2_hash:
            return check_password_hash(self.security_answer_2_hash, cleaned)
        return False

    def __repr__(self) -> str:
        return f"<User id={self.id} username={self.username!r} role={self.role!r}>"


class UserProfile(db.Model):
    """Extended profile, XP, level, avatar, and aggregate stats."""

    __tablename__ = "user_profiles"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    display_name = db.Column(db.String(60), nullable=False)
    bio = db.Column(db.String(400), nullable=False, default="")
    avatar_key = db.Column(db.String(60), nullable=False, default="owl_scholar")
    country = db.Column(db.String(60), nullable=False, default="Global")
    xp = db.Column(db.Integer, nullable=False, default=0, index=True)
    level = db.Column(db.Integer, nullable=False, default=1, index=True)
    rank_title = db.Column(db.String(40), nullable=False, default="Word Novice")
    total_games_played = db.Column(db.Integer, nullable=False, default=0)
    total_victories = db.Column(db.Integer, nullable=False, default=0)
    total_score = db.Column(db.Integer, nullable=False, default=0)
    total_words_solved = db.Column(db.Integer, nullable=False, default=0)
    total_hints_used = db.Column(db.Integer, nullable=False, default=0)
    best_single_score = db.Column(db.Integer, nullable=False, default=0)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    __table_args__ = (
        CheckConstraint("xp >= 0", name="ck_profile_xp_non_neg"),
        CheckConstraint("level >= 1", name="ck_profile_level_min"),
        CheckConstraint("total_games_played >= 0", name="ck_profile_games_non_neg"),
        CheckConstraint("total_victories >= 0", name="ck_profile_victories_non_neg"),
    )

    user = db.relationship("User", back_populates="profile")

    @property
    def win_percentage(self) -> float:
        if self.total_games_played <= 0:
            return 0.0
        return round((self.total_victories / self.total_games_played) * 100.0, 1)


class UserSetting(db.Model):
    """Per-user gameplay, accessibility, localization, and audio preferences."""

    __tablename__ = "user_settings"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    sound_enabled = db.Column(db.Boolean, nullable=False, default=True)
    sound_volume = db.Column(db.Integer, nullable=False, default=70)
    preferred_difficulty = db.Column(db.String(20), nullable=False, default="intermediate")
    locale = db.Column(db.String(10), nullable=False, default="en")
    high_contrast = db.Column(db.Boolean, nullable=False, default=False)
    reduced_motion = db.Column(db.Boolean, nullable=False, default=False)
    large_tiles = db.Column(db.Boolean, nullable=False, default=False)
    keyboard_hints = db.Column(db.Boolean, nullable=False, default=True)
    show_timer = db.Column(db.Boolean, nullable=False, default=True)
    profile_public = db.Column(db.Boolean, nullable=False, default=True)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    __table_args__ = (
        CheckConstraint("sound_volume BETWEEN 0 AND 100", name="ck_settings_volume_range"),
        CheckConstraint(
            "preferred_difficulty IN ('beginner', 'intermediate', 'advanced', 'expert')",
            name="ck_settings_difficulty",
        ),
    )

    user = db.relationship("User", back_populates="settings")


class Friendship(db.Model):
    """Mutual or pending friend links for the Friends Leaderboard."""

    __tablename__ = "friendships"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    friend_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    status = db.Column(db.String(20), nullable=False, default="accepted")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    __table_args__ = (
        UniqueConstraint("user_id", "friend_id", name="uq_friendship_pair"),
        CheckConstraint("user_id != friend_id", name="ck_friendship_no_self"),
        CheckConstraint("status IN ('pending', 'accepted')", name="ck_friendship_status"),
    )

    user = db.relationship("User", foreign_keys=[user_id])
    friend = db.relationship("User", foreign_keys=[friend_id])


class LoginAttempt(db.Model):
    """Persistent login attempt log supporting local rate limiting."""

    __tablename__ = "login_attempts"

    id = db.Column(db.Integer, primary_key=True)
    identifier = db.Column(db.String(120), nullable=False, index=True)
    ip_address = db.Column(db.String(64), nullable=False, index=True)
    succeeded = db.Column(db.Boolean, nullable=False, default=False)
    attempted_at = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)

    __table_args__ = (
        Index("ix_login_attempts_lookup", "identifier", "ip_address", "attempted_at"),
    )

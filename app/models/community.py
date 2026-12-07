"""Community and learning models: Spaced-Repetition Study, Custom Puzzles, and Tournaments."""

from __future__ import annotations

from sqlalchemy import CheckConstraint, UniqueConstraint

from app.extensions import db
from app.models.user import utcnow


class StudyCard(db.Model):
    """Per-user SM-2 spaced repetition state for vocabulary words."""

    __tablename__ = "study_cards"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    word_id = db.Column(
        db.Integer,
        db.ForeignKey("words.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    repetitions = db.Column(db.Integer, nullable=False, default=0)
    interval_days = db.Column(db.Integer, nullable=False, default=0)
    ease_factor = db.Column(db.Float, nullable=False, default=2.5)
    lapses = db.Column(db.Integer, nullable=False, default=0)
    is_mastered = db.Column(db.Boolean, nullable=False, default=False)
    next_review_at = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)
    last_reviewed_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    __table_args__ = (
        UniqueConstraint("user_id", "word_id", name="uq_study_user_word"),
        CheckConstraint("ease_factor >= 1.3", name="ck_study_ease_min"),
    )

    word = db.relationship("Word")


class CustomPuzzle(db.Model):
    """User-created or admin-curated custom puzzles playable offline."""

    __tablename__ = "custom_puzzles"

    id = db.Column(db.Integer, primary_key=True)
    creator_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    game_slug = db.Column(db.String(40), nullable=False, index=True)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(300), nullable=False, default="")
    difficulty = db.Column(db.String(20), nullable=False, default="intermediate")
    words_json = db.Column(db.Text, nullable=False, default="[]")
    is_public = db.Column(db.Boolean, nullable=False, default=True, index=True)
    plays_count = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    __table_args__ = (
        CheckConstraint(
            "difficulty IN ('beginner', 'intermediate', 'advanced', 'expert')",
            name="ck_custom_puzzle_diff",
        ),
    )

    creator = db.relationship("User")


class Tournament(db.Model):
    """Offline multi-round WordVerse tournament competition."""

    __tablename__ = "tournaments"

    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(60), unique=True, nullable=False, index=True)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(350), nullable=False, default="")
    difficulty = db.Column(db.String(20), nullable=False, default="intermediate")
    rounds_json = db.Column(db.Text, nullable=False, default="[]")
    status = db.Column(db.String(20), nullable=False, default="open", index=True)
    starts_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    ends_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    __table_args__ = (
        CheckConstraint("status IN ('upcoming', 'open', 'completed')", name="ck_tournament_status"),
    )

    entries = db.relationship(
        "TournamentEntry",
        back_populates="tournament",
        cascade="all, delete-orphan",
    )


class TournamentEntry(db.Model):
    """Per-player tournament registration and cumulative round score."""

    __tablename__ = "tournament_entries"

    id = db.Column(db.Integer, primary_key=True)
    tournament_id = db.Column(
        db.Integer,
        db.ForeignKey("tournaments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    rounds_completed = db.Column(db.Integer, nullable=False, default=0)
    total_score = db.Column(db.Integer, nullable=False, default=0)
    total_time_seconds = db.Column(db.Integer, nullable=False, default=0)
    completed_slugs_json = db.Column(db.Text, nullable=False, default="[]")
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    __table_args__ = (
        UniqueConstraint("tournament_id", "user_id", name="uq_tournament_user"),
    )

    tournament = db.relationship("Tournament", back_populates="entries")
    user = db.relationship("User")


class WordClub(db.Model):
    """A player-created community space with a unique short join code."""

    __tablename__ = "word_clubs"

    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = db.Column(db.String(60), nullable=False)
    slug = db.Column(db.String(72), unique=True, nullable=False, index=True)
    description = db.Column(db.String(350), nullable=False, default="")
    join_code = db.Column(db.String(12), unique=True, nullable=False, index=True)
    visibility = db.Column(db.String(16), nullable=False, default="public")
    member_limit = db.Column(db.Integer, nullable=False, default=50)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    __table_args__ = (
        CheckConstraint("visibility IN ('public', 'private')", name="ck_word_club_visibility"),
        CheckConstraint("member_limit BETWEEN 2 AND 500", name="ck_word_club_member_limit"),
    )

    owner = db.relationship("User")
    members = db.relationship("WordClubMember", back_populates="club", cascade="all, delete-orphan")
    posts = db.relationship("WordClubPost", back_populates="club", cascade="all, delete-orphan")


class WordClubMember(db.Model):
    """Membership and role inside a WordVerse club."""

    __tablename__ = "word_club_members"

    id = db.Column(db.Integer, primary_key=True)
    club_id = db.Column(db.Integer, db.ForeignKey("word_clubs.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    role = db.Column(db.String(16), nullable=False, default="member")
    joined_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    __table_args__ = (
        UniqueConstraint("club_id", "user_id", name="uq_word_club_member"),
        CheckConstraint("role IN ('owner', 'moderator', 'member')", name="ck_word_club_role"),
    )

    club = db.relationship("WordClub", back_populates="members")
    user = db.relationship("User")


class WordClubPost(db.Model):
    """Short, moderated text post inside a club."""

    __tablename__ = "word_club_posts"

    id = db.Column(db.Integer, primary_key=True)
    club_id = db.Column(db.Integer, db.ForeignKey("word_clubs.id", ondelete="CASCADE"), nullable=False, index=True)
    author_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    body = db.Column(db.String(700), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    club = db.relationship("WordClub", back_populates="posts")
    author = db.relationship("User")


class SocialActivity(db.Model):
    """Append-only activity feed event visible to the actor and accepted friends."""

    __tablename__ = "social_activities"

    id = db.Column(db.Integer, primary_key=True)
    actor_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    event_type = db.Column(db.String(40), nullable=False, index=True)
    message = db.Column(db.String(240), nullable=False)
    payload_json = db.Column(db.Text, nullable=False, default="{}")
    visibility = db.Column(db.String(16), nullable=False, default="friends")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)

    __table_args__ = (
        CheckConstraint("visibility IN ('private', 'friends', 'public')", name="ck_social_activity_visibility"),
    )

    actor = db.relationship("User")


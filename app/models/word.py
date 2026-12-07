"""Offline word database models: WordCategories and Words."""

from __future__ import annotations

from sqlalchemy import CheckConstraint, Index

from app.extensions import db
from app.models.user import utcnow


class WordCategory(db.Model):
    """Semantic category for offline words (e.g., Science, Literature, Everyday)."""

    __tablename__ = "word_categories"

    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(40), unique=True, nullable=False, index=True)
    name = db.Column(db.String(60), unique=True, nullable=False)
    description = db.Column(db.String(250), nullable=False, default="")
    icon = db.Column(db.String(40), nullable=False, default="bi-book")
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    words = db.relationship("Word", back_populates="category", lazy="dynamic")

    def __repr__(self) -> str:
        return f"<WordCategory slug={self.slug!r} name={self.name!r}>"


class Word(db.Model):
    """Offline word dictionary entry with meaning, synonyms, antonyms, and difficulty."""

    __tablename__ = "words"

    id = db.Column(db.Integer, primary_key=True)
    text = db.Column(db.String(48), unique=True, nullable=False, index=True)
    length = db.Column(db.Integer, nullable=False, index=True)
    difficulty = db.Column(db.String(20), nullable=False, default="intermediate", index=True)
    category_id = db.Column(
        db.Integer,
        db.ForeignKey("word_categories.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    meaning = db.Column(db.Text, nullable=False)
    example_sentence = db.Column(db.String(300), nullable=False, default="")
    synonyms_json = db.Column(db.Text, nullable=False, default="[]")
    antonyms_json = db.Column(db.Text, nullable=False, default="[]")
    part_of_speech = db.Column(db.String(24), nullable=False, default="noun")
    phonetic_hint = db.Column(db.String(80), nullable=False, default="")
    frequency_score = db.Column(db.Integer, nullable=False, default=50)
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    is_wordle_target = db.Column(db.Boolean, nullable=False, default=False, index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    __table_args__ = (
        CheckConstraint("length >= 2 AND length <= 48", name="ck_word_length_bounds"),
        CheckConstraint(
            "difficulty IN ('beginner', 'intermediate', 'advanced', 'expert')",
            name="ck_word_difficulty",
        ),
        Index("ix_words_lookup_mode", "is_active", "difficulty", "length"),
    )

    category = db.relationship("WordCategory", back_populates="words")

    def __repr__(self) -> str:
        return f"<Word text={self.text!r} difficulty={self.difficulty!r}>"

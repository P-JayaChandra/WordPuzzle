"""SM-2 Spaced-Repetition vocabulary flashcard and study deck service."""

from __future__ import annotations

import datetime as dt
from typing import Any

from app.extensions import db
from app.models import StudyCard, Word
from app.models.user import utcnow


class StudyService:
    """Implements offline SM-2 spaced repetition scheduling and deck building."""

    @staticmethod
    def enroll_words(user_id: int, difficulty: str | None = None, limit: int = 12) -> int:
        """Add unstudied active dictionary words into the user's flashcard deck."""
        existing_ids = {
            row[0] for row in db.session.query(StudyCard.word_id).filter_by(user_id=user_id).all()
        }
        q = Word.query.filter(Word.is_active.is_(True))
        if difficulty in {"beginner", "intermediate", "advanced", "expert"}:
            q = q.filter(Word.difficulty == difficulty)
        candidates = q.order_by(Word.frequency_score.desc(), Word.id.asc()).all()

        added = 0
        now = utcnow()
        for word in candidates:
            if word.id in existing_ids:
                continue
            db.session.add(
                StudyCard(
                    user_id=user_id,
                    word_id=word.id,
                    repetitions=0,
                    interval_days=0,
                    ease_factor=2.5,
                    next_review_at=now,
                )
            )
            added += 1
            if added >= limit:
                break
        if added:
            db.session.commit()
        return added

    @staticmethod
    def add_single_word(user_id: int, word_id: int) -> StudyCard | None:
        """Ensure a specific word is enrolled in the user's study deck."""
        word = db.session.get(Word, word_id)
        if word is None:
            return None
        card = StudyCard.query.filter_by(user_id=user_id, word_id=word_id).first()
        if card is not None:
            return card
        card = StudyCard(user_id=user_id, word_id=word_id, next_review_at=utcnow())
        db.session.add(card)
        db.session.commit()
        return card

    @staticmethod
    def apply_sm2_review(card: StudyCard, quality: int) -> StudyCard:
        """Update SM-2 interval, repetitions, and ease factor for quality in [0..5]."""
        q = max(0, min(5, int(quality)))
        now = utcnow()

        if q < 3:
            card.repetitions = 0
            card.interval_days = 1
            card.lapses += 1
            card.is_mastered = False
        else:
            if card.repetitions == 0:
                card.interval_days = 1
            elif card.repetitions == 1:
                card.interval_days = 6
            else:
                card.interval_days = max(1, int(round(card.interval_days * card.ease_factor)))
            card.repetitions += 1
            if card.repetitions >= 3 and card.interval_days >= 14:
                card.is_mastered = True

        # Standard SM-2 ease update
        delta = 0.1 - (5 - q) * (0.08 + (5 - q) * 0.02)
        card.ease_factor = round(max(1.3, card.ease_factor + delta), 2)
        card.last_reviewed_at = now
        card.next_review_at = now + dt.timedelta(days=card.interval_days)
        db.session.commit()

        from app.services.quest_service import QuestService

        QuestService.record_event(card.user_id, "study_review")
        return card

    @staticmethod
    def get_deck_summary(user_id: int) -> dict[str, Any]:
        """Return total, due, mastered counts and next due cards."""
        now = utcnow()
        total = StudyCard.query.filter_by(user_id=user_id).count()
        due_cards = (
            StudyCard.query.filter(
                StudyCard.user_id == user_id,
                StudyCard.next_review_at <= now,
            )
            .order_by(StudyCard.next_review_at.asc())
            .limit(20)
            .all()
        )
        mastered = StudyCard.query.filter_by(user_id=user_id, is_mastered=True).count()
        all_cards = (
            StudyCard.query.filter_by(user_id=user_id)
            .order_by(StudyCard.next_review_at.asc())
            .limit(40)
            .all()
        )
        return {
            "total_cards": total,
            "due_count": len(due_cards),
            "mastered_count": mastered,
            "due_cards": due_cards,
            "all_cards": all_cards,
        }

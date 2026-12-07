"""Offline multi-round tournament management and standings service."""

from __future__ import annotations

import json
from typing import Any

from app.extensions import db
from app.models import Tournament, TournamentEntry, User, UserProfile


DEFAULT_TOURNAMENTS: tuple[dict[str, Any], ...] = (
    {
        "slug": "lexicon-triathlon",
        "title": "Lexicon Triathlon Open",
        "description": "Compete across Wordle Challenge, Anagram Master, and Vocabulary Quiz for highest combined score.",
        "difficulty": "intermediate",
        "rounds": ["wordle", "anagram", "vocab_quiz"],
    },
    {
        "slug": "grand-wordsmith-cup",
        "title": "Grand Wordsmith Decathlon",
        "description": "Four-arena test of speed and deduction: Word Search, Word Connect, Spelling Challenge, and Crossword.",
        "difficulty": "advanced",
        "rounds": ["word_search", "word_connect", "spelling", "crossword"],
    },
)


class TournamentService:
    """Manages local tournament seeding, registration, round submissions, and standings."""

    @staticmethod
    def sync_default_tournaments() -> int:
        created = 0
        for item in DEFAULT_TOURNAMENTS:
            if not Tournament.query.filter_by(slug=item["slug"]).first():
                t = Tournament(
                    slug=item["slug"],
                    title=item["title"],
                    description=item["description"],
                    difficulty=item["difficulty"],
                    rounds_json=json.dumps(item["rounds"]),
                    status="open",
                )
                db.session.add(t)
                created += 1
        if created:
            db.session.commit()
        return created

    @staticmethod
    def join_tournament(tournament_id: int, user_id: int) -> TournamentEntry | None:
        t = db.session.get(Tournament, tournament_id)
        if t is None or t.status != "open":
            return None
        entry = TournamentEntry.query.filter_by(tournament_id=tournament_id, user_id=user_id).first()
        if entry is None:
            entry = TournamentEntry(tournament_id=tournament_id, user_id=user_id)
            db.session.add(entry)
            db.session.commit()
        return entry

    @staticmethod
    def record_round_result(
        tournament_id: int,
        user_id: int,
        game_slug: str,
        score: int,
        duration_seconds: int,
    ) -> TournamentEntry | None:
        entry = TournamentEntry.query.filter_by(tournament_id=tournament_id, user_id=user_id).first()
        if entry is None:
            entry = TournamentService.join_tournament(tournament_id, user_id)
        if entry is None:
            return None
        try:
            done_slugs = json.loads(entry.completed_slugs_json or "[]")
        except (json.JSONDecodeError, TypeError):
            done_slugs = []

        if game_slug not in done_slugs:
            done_slugs.append(game_slug)
            entry.rounds_completed = len(done_slugs)
            entry.total_score += max(0, int(score))
            entry.total_time_seconds += max(0, int(duration_seconds))
            entry.completed_slugs_json = json.dumps(done_slugs)
            db.session.commit()
        return entry

    @staticmethod
    def get_standings(tournament_id: int) -> list[dict[str, Any]]:
        rows = (
            db.session.query(TournamentEntry, User, UserProfile)
            .join(User, User.id == TournamentEntry.user_id)
            .outerjoin(UserProfile, UserProfile.user_id == User.id)
            .filter(TournamentEntry.tournament_id == tournament_id)
            .order_by(
                TournamentEntry.total_score.desc(),
                TournamentEntry.rounds_completed.desc(),
                TournamentEntry.total_time_seconds.asc(),
            )
            .all()
        )
        return [
            {
                "rank": idx,
                "user_id": user.id,
                "username": user.username,
                "display_name": profile.display_name if profile else user.username,
                "avatar_key": profile.avatar_key if profile else "owl_scholar",
                "rounds_completed": entry.rounds_completed,
                "total_score": entry.total_score,
                "total_time_seconds": entry.total_time_seconds,
            }
            for idx, (entry, user, profile) in enumerate(rows, start=1)
        ]

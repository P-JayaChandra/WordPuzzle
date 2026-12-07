"""Unit tests for SM-2 StudyService, TournamentService, and ChartService."""

from __future__ import annotations

from app.models import Game, GameScore, StudyCard, Tournament
from app.extensions import db
from app.services.chart_service import ChartService
from app.services.study_service import StudyService
from app.services.tournament_service import TournamentService


def test_sm2_study_deck_and_scheduling(app, player_user):
    with app.app_context():
        added = StudyService.enroll_words(player_user, difficulty="beginner", limit=5)
        assert added == 5

        summary = StudyService.get_deck_summary(player_user)
        assert summary["total_cards"] == 5
        assert summary["due_count"] == 5

        card = summary["due_cards"][0]
        StudyService.apply_sm2_review(card, quality=5)
        assert card.repetitions == 1
        assert card.interval_days == 1

        StudyService.apply_sm2_review(card, quality=5)
        assert card.repetitions == 2
        assert card.interval_days == 6

        StudyService.apply_sm2_review(card, quality=5)
        assert card.repetitions == 3
        assert card.interval_days >= 14
        assert card.is_mastered is True

        # Failed recall resets repetitions and increments lapses
        StudyService.apply_sm2_review(card, quality=1)
        assert card.repetitions == 0
        assert card.lapses == 1
        assert card.is_mastered is False


def test_tournament_enrollment_scoring_and_charts(app, player_user):
    with app.app_context():
        t = Tournament.query.first()
        assert t is not None
        entry = TournamentService.join_tournament(t.id, player_user)
        assert entry is not None

        TournamentService.record_round_result(t.id, player_user, "wordle", score=450, duration_seconds=42)
        TournamentService.record_round_result(t.id, player_user, "anagram", score=320, duration_seconds=55)
        standings = TournamentService.get_standings(t.id)
        assert len(standings) == 1
        assert standings[0]["total_score"] == 770
        assert standings[0]["rounds_completed"] == 2

        # Chart data
        game = Game.query.filter_by(slug="wordle").first()
        db.session.add(
            GameScore(
                user_id=player_user,
                game_id=game.id,
                mode="practice",
                difficulty="beginner",
                score=400,
                xp_earned=85,
                won=True,
                accuracy=90.0,
                duration_seconds=30,
            )
        )
        db.session.commit()

        ts = ChartService.user_xp_timeseries(player_user, days=14)
        assert len(ts["labels"]) == 14
        assert sum(ts["values"]) == 85

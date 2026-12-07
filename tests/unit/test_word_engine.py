"""Unit tests for OfflineLexicon, WordValidator, and WordGenerator."""

from __future__ import annotations

from app.extensions import db
from app.models import Game, GameSession
from app.word_engine import OfflineLexicon, WordGenerator, WordValidator


def test_word_validator_and_anagram(app):
    with app.app_context():
        assert WordValidator.is_known_word("spark") is True
        assert WordValidator.is_known_word("zzzzqqqq") is False
        assert WordValidator.can_form_from_letters("STAR", "EARTHS") is True
        assert WordValidator.can_form_from_letters("ZZZ", "EARTHS") is False
        assert WordValidator.is_anagram("EARTH", "HEART") is True
        assert WordValidator.is_anagram("STONE", "SPARK") is False
        assert WordValidator.classify_difficulty("CAT") == "beginner"
        assert WordValidator.classify_difficulty("QUARTZ") in {"intermediate", "advanced", "expert"}


def test_spelling_variants_and_distractors(app):
    with app.app_context():
        variants = WordValidator.common_spelling_variants("BALLOON")
        assert len(variants) >= 2
        assert "BALLOON" not in variants

        word_obj = WordValidator.get_word_record("SPARK")
        assert word_obj is not None
        syns = OfflineLexicon.parse_list(word_obj.synonyms_json)
        assert len(syns) >= 1
        distractors = WordGenerator.build_vocab_distractors(word_obj, field="meaning", count=3)
        assert len(distractors) == 3
        assert word_obj.meaning not in distractors


def test_anti_repeat_recent_user_words(app, player_user):
    with app.app_context():
        game = Game.query.filter_by(slug="wordle").first()
        sess = GameSession(
            session_token="tok_recent_1",
            user_id=player_user,
            game_id=game.id,
            mode="practice",
            difficulty="beginner",
            status="won",
            seed_words_json='["SPARK", "LIGHT"]',
        )
        db.session.add(sess)
        db.session.commit()

        recent = WordValidator.recent_user_words(player_user, game.id)
        assert "SPARK" in recent
        assert "LIGHT" in recent

        picked = WordGenerator.pick_words(
            count=3,
            min_length=5,
            max_length=5,
            exclude_words=recent,
            wordle_only=True,
        )
        assert len(picked) == 3
        assert all(w.text not in {"SPARK", "LIGHT"} for w in picked)

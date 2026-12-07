"""Unit tests for QuestService, NotificationService, and MorphologyAnalyzer."""

from __future__ import annotations

from app.extensions import db
from app.models import User
from app.services.notification_service import NotificationService
from app.services.quest_service import QuestService
from app.word_engine.morphology import MorphologyAnalyzer


def test_morphology_analysis_and_rhymes():
    info = MorphologyAnalyzer.analyze_word("UNHAPPY")
    assert info["word"] == "UNHAPPY"
    assert info["length"] == 7
    assert "UN" in info["prefixes"]
    assert info["tile_score"] > 10
    assert MorphologyAnalyzer.is_palindrome("RADAR") is True
    assert MorphologyAnalyzer.is_palindrome("SPARK") is False
    assert MorphologyAnalyzer.is_isogram("SPARK") is True
    assert MorphologyAnalyzer.is_isogram("APPLE") is False

    rhymes = MorphologyAnalyzer.find_suffix_rhymes("SPARK", ["LARK", "DARK", "STONE", "MARK"])
    assert rhymes == ["DARK", "LARK", "MARK"]

    freq = MorphologyAnalyzer.letter_frequency(["AAA", "BB", "C"])
    assert freq == [("A", 3), ("B", 2), ("C", 1)]


def test_quest_lifecycle_and_notifications(app, player_user):
    with app.app_context():
        user = db.session.get(User, player_user)
        QuestService.sync_default_quests()

        completed = QuestService.record_event(user.id, "game_won", "wordle")
        completed_codes = {q.code for q in completed}
        assert "daily_win_1" in completed_codes

        quests = QuestService.get_user_quests(user.id)
        win_q = next(r for r in quests if r["quest"].code == "daily_win_1")
        assert win_q["completed"] is True
        assert win_q["claimed"] is False

        ok, msg, xp = QuestService.claim_reward(user, win_q["quest"].id)
        assert ok is True
        assert xp == win_q["quest"].xp_reward
        assert user.profile.xp >= xp

        # Second claim is blocked
        ok2, _, _ = QuestService.claim_reward(user, win_q["quest"].id)
        assert ok2 is False

        # Notification service
        NotificationService.push(user.id, "Quest Done", msg, "quest")
        assert NotificationService.unread_count(user.id) >= 1
        cleared = NotificationService.mark_all_read(user.id)
        assert cleared >= 1
        assert NotificationService.unread_count(user.id) == 0

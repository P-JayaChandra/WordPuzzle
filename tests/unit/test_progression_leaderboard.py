"""Unit tests for XP curve, achievements, streaks, and SQLite leaderboards."""

from __future__ import annotations

from app.extensions import db
from app.models import Friendship, Game, GameSession, User
from app.services import AnalyticsService, LeaderboardService, StreakService, XPService


def test_xp_curve_and_level_progression():
    assert XPService.level_for_xp(0) == 1
    lvl_3_req = XPService.xp_required_for_level(3)
    assert XPService.level_for_xp(lvl_3_req) == 3
    prog = XPService.get_progress(lvl_3_req + 50)
    assert prog.level == 3
    assert 0.0 <= prog.progress_percent <= 100.0


def test_completion_updates_profile_streaks_achievements_and_leaderboards(app, player_user):
    with app.app_context():
        user = db.session.get(User, player_user)
        game = Game.query.filter_by(slug="wordle").first()
        sess = GameSession(
            session_token="sess_xp_test",
            user_id=user.id,
            game_id=game.id,
            mode="daily",
            difficulty="expert",
            status="active",
        )
        db.session.add(sess)
        db.session.commit()

        summary = AnalyticsService.record_game_completion(
            user=user,
            game=game,
            session_obj=sess,
            won=True,
            score=1100,
            accuracy=100.0,
            hints_used=0,
            duration_seconds=35,
        )
        assert summary["won"] is True
        assert summary["xp_earned"] > 100
        unlocked_codes = {a["code"] for a in summary["unlocked_achievements"]}
        assert "first_victory" in unlocked_codes
        assert "daily_conqueror" in unlocked_codes
        assert "expert_victor" in unlocked_codes
        assert "high_score_1000" in unlocked_codes

        # Verify leaderboard ranking queries
        global_rows = LeaderboardService.query_rankings(period="global", metric="xp")
        assert any(r.user_id == user.id for r in global_rows)

        scholar = User.query.filter_by(username="scholar").first()
        db.session.add(Friendship(user_id=user.id, friend_id=scholar.id, status="accepted"))
        db.session.commit()
        friends_rows = LeaderboardService.query_rankings(
            period="friends", metric="score", current_user_id=user.id
        )
        assert {r.user_id for r in friends_rows} == {user.id, scholar.id}

        snap_count = LeaderboardService.refresh_snapshot("global", "xp")
        assert snap_count >= 2


def test_daily_challenge_determinism(app):
    with app.app_context():
        game = Game.query.filter_by(slug="wordle").first()
        c1 = StreakService.get_or_create_challenge(game, "daily")
        c2 = StreakService.get_or_create_challenge(game, "daily")
        assert c1.id == c2.id
        assert c1.seed_payload_json == c2.seed_payload_json

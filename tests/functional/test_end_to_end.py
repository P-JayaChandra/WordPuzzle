"""End-to-end functional tests simulating complete gameplay loops through HTTP + SQLite."""

from __future__ import annotations

from app.extensions import db
from app.models import GameSession, User


def test_end_to_end_wordle_pause_resume_and_completion(logged_in_client, app, player_user):
    # Start a Wordle game
    start_res = logged_in_client.post(
        "/api/games/wordle/start",
        json={"difficulty": "beginner", "mode": "practice"},
    )
    assert start_res.status_code == 200
    start_data = start_res.get_json()
    assert start_data["ok"] is True
    token = start_data["session_token"]
    assert start_data["state"]["target"] is None  # Secret never leaked before completion

    # Pause & Resume
    pause_res = logged_in_client.post(
        f"/api/games/session/{token}/pause",
        json={"elapsed_seconds": 18},
    )
    assert pause_res.status_code == 200
    assert pause_res.get_json()["status"] == "paused"

    resume_res = logged_in_client.post(f"/api/games/session/{token}/resume", json={})
    assert resume_res.status_code == 200
    assert resume_res.get_json()["status"] == "active"

    # Request a hint
    hint_res = logged_in_client.post(
        f"/api/games/session/{token}/action",
        json={"action": "hint", "elapsed_seconds": 22},
    )
    assert hint_res.status_code == 200
    assert hint_res.get_json()["ok"] is True

    # Look up the generated target word from DB to simulate solving it cleanly
    with app.app_context():
        import json
        sess = GameSession.query.filter_by(session_token=token).first()
        target = json.loads(sess.state_json)["target"]

    win_res = logged_in_client.post(
        f"/api/games/session/{token}/action",
        json={"action": "guess", "guess": target, "elapsed_seconds": 30},
    )
    assert win_res.status_code == 200
    win_data = win_res.get_json()
    assert win_data["finished"] is True
    assert win_data["won"] is True
    assert win_data["completion"]["xp_earned"] > 0

    with app.app_context():
        user = db.session.get(User, player_user)
        assert user.profile.total_games_played == 1
        assert user.profile.total_victories == 1
        assert user.profile.xp > 0
        assert user.streak.current_daily_streak == 1


def test_end_to_end_all_eight_games_start_and_timeout(logged_in_client):
    for slug in (
        "wordle",
        "word_search",
        "word_connect",
        "anagram",
        "crossword",
        "spelling",
        "word_scramble",
        "vocab_quiz",
    ):
        start_res = logged_in_client.post(
            f"/api/games/{slug}/start",
            json={"difficulty": "beginner", "mode": "practice"},
        )
        assert start_res.status_code == 200, f"Start failed for {slug}"
        token = start_res.get_json()["session_token"]

        timeout_res = logged_in_client.post(f"/api/games/session/{token}/timeout", json={})
        assert timeout_res.status_code == 200, f"Timeout failed for {slug}"
        assert timeout_res.get_json()["finished"] is True

"""Integration tests for public, auth, profile, leaderboard, achievements, and game routes."""

from __future__ import annotations


def test_public_pages_render_cleanly(client):
    for path in ("/", "/games", "/about", "/help", "/leaderboard/", "/achievements/", "/auth/login", "/auth/register"):
        res = client.get(path)
        assert res.status_code == 200, f"Failed on {path}"

    # Verify 404 handler renders cleanly
    res_404 = client.get("/nonexistent-wordverse-route")
    assert res_404.status_code == 404


def test_registration_login_logout_and_forgot_password(client):
    # Register new player
    res = client.post(
        "/auth/register",
        data={
            "username": "new_player",
            "display_name": "New Player",
            "email": "new_player@wordverse.local",
            "password": "Password123",
            "confirm_password": "Password123",
            "avatar_key": "cyber_fox",
            "security_question_1": "What was the name of your first school?",
            "security_answer_1": "oak ridge",
            "security_question_2": "In what city were you born?",
            "security_answer_2": "seattle",
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"New Player" in res.data

    # Logout
    res = client.post("/auth/logout", follow_redirects=True)
    assert res.status_code == 200

    # Forgot password step 1: locate account
    res = client.post("/auth/forgot-password", data={"identifier": "new_player"})
    assert res.status_code == 200
    assert b"oak ridge" not in res.data  # Answer hash never leaked!
    assert b"What was the name of your first school?" in res.data

    # Forgot password step 2: reset password
    res = client.post(
        "/auth/forgot-password",
        data={
            "step": "reset",
            "answer_1": "oak ridge",
            "answer_2": "seattle",
            "new_password": "UpdatedPassword99",
            "confirm_password": "UpdatedPassword99",
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Welcome Back" in res.data

    # Sign in with updated password
    res = client.post(
        "/auth/login",
        data={"identifier": "new_player", "password": "UpdatedPassword99"},
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"New Player" in res.data


def test_login_rate_limiting_http_429(client, player_user):
    for _ in range(5):
        res = client.post("/auth/login", data={"identifier": "tester1", "password": "bad"})
        assert res.status_code == 401
    res = client.post("/auth/login", data={"identifier": "tester1", "password": "bad"})
    assert res.status_code == 429


def test_guest_mode_and_all_eight_game_pages(client):
    res = client.post("/auth/guest", follow_redirects=True)
    assert res.status_code == 200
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
        page = client.get(f"/play/{slug}")
        assert page.status_code == 200, f"Game page failed: {slug}"


def test_profile_edit_settings_friends_and_locale(logged_in_client):
    res = logged_in_client.post(
        "/profile/edit",
        data={
            "display_name": "Tester Prime",
            "country": "Canada",
            "bio": "Loves crosswords and wordle.",
            "avatar_key": "emerald_phoenix",
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Tester Prime" in res.data

    res = logged_in_client.post(
        "/profile/settings",
        data={
            "preferred_difficulty": "advanced",
            "locale": "es",
            "sound_volume": "80",
            "sound_enabled": "on",
            "high_contrast": "on",
            "show_timer": "on",
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Preferencias" in res.data or b"Ajustes" in res.data or b"Preferences saved" in res.data

    # Switch back to English
    res = logged_in_client.get("/locale/en", follow_redirects=True)
    assert res.status_code == 200

    # Add seeded friend
    res = logged_in_client.post(
        "/profile/friends",
        data={"action": "add", "username": "scholar"},
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"scholar" in res.data

    # Check logged-in dashboard, leaderboard filters, and achievements page
    assert logged_in_client.get("/dashboard").status_code == 200
    assert logged_in_client.get("/achievements/").status_code == 200
    for period in ("global", "weekly", "monthly", "friends"):
        for metric in ("xp", "score", "win_rate", "streak"):
            lb = logged_in_client.get(f"/leaderboard/?period={period}&metric={metric}")
            assert lb.status_code == 200

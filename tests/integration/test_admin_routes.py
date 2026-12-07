"""Integration tests for role-based admin authorization, CRUD, and CSV exports."""

from __future__ import annotations


def test_admin_routes_require_admin_role(app, player_user):
    anon_client = app.test_client()
    # Unauthenticated -> redirected to login
    res = anon_client.get("/admin/")
    assert res.status_code == 302

    # Regular player -> 403 Forbidden
    player_client = app.test_client()
    player_client.post("/auth/login", data={"identifier": "tester1", "password": "TestPassword123"})
    res_player = player_client.get("/admin/")
    assert res_player.status_code == 403


def test_admin_dashboard_word_crud_announcement_and_csv_export(admin_client):
    assert admin_client.get("/admin/").status_code == 200
    assert admin_client.get("/admin/users").status_code == 200
    assert admin_client.get("/admin/categories").status_code == 200
    assert admin_client.get("/admin/achievements").status_code == 200
    assert admin_client.get("/admin/logs").status_code == 200

    # Add a word via admin panel
    res = admin_client.post(
        "/admin/words",
        data={
            "action": "create",
            "word": "ASTUTE",
            "difficulty": "advanced",
            "category_id": "1",
            "part_of_speech": "adjective",
            "meaning": "Having an ability to accurately assess situations.",
            "synonyms": "shrewd, sharp",
            "antonyms": "naive",
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"ASTUTE" in res.data

    # Publish an announcement
    res_ann = admin_client.post(
        "/admin/announcements",
        data={
            "action": "create",
            "title": "Tournament Night",
            "severity": "event",
            "message": "Double practice streaks all evening!",
        },
        follow_redirects=True,
    )
    assert res_ann.status_code == 200
    assert b"Tournament Night" in res_ann.data

    # Export CSV reports
    for report in ("users", "scores", "words"):
        csv_res = admin_client.get(f"/admin/export/{report}")
        assert csv_res.status_code == 200
        assert "text/csv" in csv_res.content_type
        assert len(csv_res.data) > 10


def test_admin_user_category_and_achievement_mutations(admin_client, app, player_user):
    # Toggle player active status off and back on
    res = admin_client.post(
        "/admin/users",
        data={"action": "toggle_active", "user_id": str(player_user)},
        follow_redirects=True,
    )
    assert res.status_code == 200
    res = admin_client.post(
        "/admin/users",
        data={"action": "toggle_active", "user_id": str(player_user)},
        follow_redirects=True,
    )
    assert res.status_code == 200

    # Create a new category
    res_cat = admin_client.post(
        "/admin/categories",
        data={"action": "create", "name": "Mythology", "slug": "mythology", "description": "Legends and epics."},
        follow_redirects=True,
    )
    assert res_cat.status_code == 200
    assert b"Mythology" in res_cat.data

    # Create a custom achievement
    res_ach = admin_client.post(
        "/admin/achievements",
        data={
            "action": "create",
            "code": "custom_badge_1",
            "name": "Custom Master",
            "description": "Win 2 games.",
            "tier": "silver",
            "xp_reward": "200",
            "criteria_type": "total_victories",
            "criteria_value": "2",
        },
        follow_redirects=True,
    )
    assert res_ach.status_code == 200
    assert b"Custom Master" in res_ach.data

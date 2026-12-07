"""Milestone 4 integration coverage for admin analytics and exports."""

from __future__ import annotations


def test_admin_analytics_requires_admin(app, player_user):
    anonymous = app.test_client()
    assert anonymous.get("/admin/analytics").status_code == 302

    player = app.test_client()
    player.post("/auth/login", data={"identifier": "tester1", "password": "TestPassword123"})
    assert player.get("/admin/analytics").status_code == 403


def test_admin_analytics_page_and_period_selection(admin_client):
    response = admin_client.get("/admin/analytics?days=14")
    assert response.status_code == 200
    assert b"Platform Analytics" in response.data
    assert b"Daily game activity" in response.data

    invalid_period = admin_client.get("/admin/analytics?days=42")
    assert invalid_period.status_code == 200


def test_admin_analytics_csv_export(admin_client):
    response = admin_client.get("/admin/analytics/export?days=30")
    assert response.status_code == 200
    assert "text/csv" in response.content_type
    assert b"Game,Slug,Plays,Wins" in response.data
    assert "attachment;" in response.headers.get("Content-Disposition", "")

"""Shared pytest fixtures for WordVerse unit, integration, and functional tests."""

from __future__ import annotations

import pytest

from app import create_app, seed_database
from app.auth.security import provision_user_records
from app.extensions import db


@pytest.fixture()
def app():
    """Create an isolated in-memory SQLite WordVerse app seeded with offline lexicon."""
    flask_app = create_app("testing")
    seed_database(flask_app, include_demo_users=True)
    yield flask_app
    with flask_app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    """Return Flask test client."""
    return app.test_client()


@pytest.fixture()
def player_user(app):
    """Create and return a fresh registered player account."""
    with app.app_context():
        user = provision_user_records(
            username="tester1",
            email="tester1@wordverse.local",
            password="TestPassword123",
            display_name="Tester One",
            role="player",
            security_q1="What was the name of your first school?",
            security_a1="northwood",
            security_q2="In what city were you born?",
            security_a2="boston",
        )
        return user.id


@pytest.fixture()
def logged_in_client(client, app, player_user):
    """Return a test client authenticated as tester1."""
    res = client.post(
        "/auth/login",
        data={"identifier": "tester1", "password": "TestPassword123"},
        follow_redirects=True,
    )
    assert res.status_code == 200
    return client


@pytest.fixture()
def admin_client(client, app):
    """Return a test client authenticated as the seeded admin user."""
    res = client.post(
        "/auth/login",
        data={"identifier": "admin", "password": "AdminWordVerse2026!"},
        follow_redirects=True,
    )
    assert res.status_code == 200
    return client

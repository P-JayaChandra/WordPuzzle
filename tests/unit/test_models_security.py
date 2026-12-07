"""Unit tests for normalized SQLite models, password hashing, and security policies."""

from __future__ import annotations

from app.auth.security import (
    clear_failed_attempts,
    create_guest_user,
    is_login_rate_limited,
    record_login_attempt,
)
from app.extensions import db
from app.models import User, Word, WordCategory
from app.utils.validators import (
    is_valid_word_token,
    sanitize_word,
    validate_email,
    validate_password_strength,
    validate_username,
)


def test_user_password_and_security_questions(app, player_user):
    with app.app_context():
        user = db.session.get(User, player_user)
        assert user is not None
        assert user.check_password("TestPassword123")
        assert not user.check_password("WrongPass")
        assert user.verify_security_answer(1, "NorthWood")
        assert user.verify_security_answer(2, "  BOSTON ")
        assert not user.verify_security_answer(1, "incorrect")


def test_guest_user_provisioning(app):
    with app.app_context():
        guest = create_guest_user()
        assert guest.is_guest is True
        assert guest.role == "guest"
        assert guest.profile is not None
        assert guest.settings is not None
        assert guest.streak is not None


def test_login_rate_limiting(app):
    with app.app_context():
        for _ in range(5):
            record_login_attempt("victim", succeeded=False, ip_address="10.0.0.5")
        limited, retry = is_login_rate_limited("victim", "10.0.0.5")
        assert limited is True
        assert retry > 0

        clear_failed_attempts("victim", "10.0.0.5")
        limited_after, _ = is_login_rate_limited("victim", "10.0.0.5")
        assert limited_after is False


def test_validators():
    assert validate_username("valid_user-1")[0] is True
    assert validate_username("x")[0] is False
    assert validate_email("User@Example.COM") == (True, "user@example.com")
    assert validate_email("not-an-email")[0] is False
    assert validate_password_strength("short")[0] is False
    assert validate_password_strength("onlyletters")[0] is False
    assert validate_password_strength("ValidPass9")[0] is True
    assert sanitize_word("  qu-iz! ") == "QUIZ"
    assert is_valid_word_token("PUZZLE") is True
    assert is_valid_word_token("A") is False


def test_word_and_category_relationships(app):
    with app.app_context():
        assert WordCategory.query.count() >= 8
        assert Word.query.count() >= 500
        sample = Word.query.filter_by(text="SPARK").first()
        assert sample is not None
        assert sample.category is not None
        assert sample.length == 5

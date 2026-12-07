"""Regression tests for authentication boundary and request hardening."""

from app.auth.security import get_client_ip, is_safe_redirect_target


def test_redirect_target_accepts_internal_path_only():
    assert is_safe_redirect_target("/dashboard")
    assert is_safe_redirect_target("/games/wordle?mode=daily")
    assert not is_safe_redirect_target("https://example.com/phish")
    assert not is_safe_redirect_target("//example.com/phish")
    assert not is_safe_redirect_target("/\\\\example.com")
    assert not is_safe_redirect_target("javascript:alert(1)")
    assert not is_safe_redirect_target("/path\nheader: value")
    assert not is_safe_redirect_target(None)


def test_forwarded_ip_is_ignored_by_default(app):
    with app.test_request_context(
        "/", environ_base={"REMOTE_ADDR": "192.0.2.10"},
        headers={"X-Forwarded-For": "203.0.113.99"},
    ):
        assert get_client_ip() == "192.0.2.10"


def test_forwarded_ip_requires_explicit_trust(app):
    app.config["TRUST_PROXY_HEADERS"] = True
    with app.test_request_context(
        "/", environ_base={"REMOTE_ADDR": "192.0.2.10"},
        headers={"X-Forwarded-For": "203.0.113.99, 198.51.100.4"},
    ):
        assert get_client_ip() == "203.0.113.99"


def test_invalid_forwarded_ip_falls_back_to_loopback(app):
    app.config["TRUST_PROXY_HEADERS"] = True
    with app.test_request_context(
        "/", environ_base={"REMOTE_ADDR": "not-an-ip"},
        headers={"X-Forwarded-For": "not-an-ip"},
    ):
        assert get_client_ip() == "127.0.0.1"

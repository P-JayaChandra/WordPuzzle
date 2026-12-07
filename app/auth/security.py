"""Local authentication security, rate limiting, and account provisioning helpers."""

from __future__ import annotations

import ipaddress
import secrets
from datetime import timedelta
from urllib.parse import urlsplit

from flask import current_app, request

from app.extensions import db
from app.models import LoginAttempt, User, UserProfile, UserSetting, UserStreak
from app.models.user import utcnow

SECURITY_QUESTIONS: tuple[str, ...] = (
    "What was the name of your first school?",
    "What is the title of your favorite book?",
    "In what city were you born?",
    "What was the name of your childhood pet?",
    "What is your favorite word or proverb?",
    "What was the model of your first computer?",
)


def get_client_ip() -> str:
    """Return a validated client address without trusting spoofable proxy headers.

    X-Forwarded-For is considered only when the deployment explicitly enables
    TRUST_PROXY_HEADERS and the app is behind a proxy configured to overwrite it.
    """
    candidate = request.remote_addr or "127.0.0.1"
    if current_app.config.get("TRUST_PROXY_HEADERS", False):
        forwarded = request.headers.get("X-Forwarded-For", "").split(",", 1)[0].strip()
        if forwarded:
            candidate = forwarded
    try:
        return str(ipaddress.ip_address(candidate))
    except ValueError:
        return "127.0.0.1"


def is_safe_redirect_target(target: str | None) -> bool:
    """Accept only same-origin relative paths for post-login redirects."""
    if not target or "\\" in target or any(ord(char) < 32 for char in target):
        return False
    parsed = urlsplit(target)
    return not parsed.scheme and not parsed.netloc and target.startswith("/") and not target.startswith("//")


def is_login_rate_limited(identifier: str, ip_address: str | None = None) -> tuple[bool, int]:
    """Check whether failed login attempts exceed the configured window limit.

    Returns (is_limited, retry_after_seconds).
    """
    max_attempts = int(current_app.config.get("LOGIN_RATE_LIMIT_MAX_ATTEMPTS", 5))
    window_seconds = int(current_app.config.get("LOGIN_RATE_LIMIT_WINDOW_SECONDS", 300))
    cutoff = utcnow() - timedelta(seconds=window_seconds)
    ip = ip_address or get_client_ip()
    normalized_id = (identifier or "").strip().lower()

    recent_failures = (
        LoginAttempt.query.filter(
            LoginAttempt.attempted_at >= cutoff,
            LoginAttempt.succeeded.is_(False),
            db.or_(
                LoginAttempt.identifier == normalized_id,
                LoginAttempt.ip_address == ip,
            ),
        )
        .order_by(LoginAttempt.attempted_at.asc())
        .all()
    )

    if len(recent_failures) < max_attempts:
        return False, 0

    oldest_relevant = recent_failures[-max_attempts].attempted_at
    unlock_at = oldest_relevant + timedelta(seconds=window_seconds)
    remaining = max(1, int((unlock_at - utcnow()).total_seconds()))
    return True, remaining


def record_login_attempt(identifier: str, succeeded: bool, ip_address: str | None = None) -> None:
    """Persist a login attempt for rate-limiting and auditing."""
    attempt = LoginAttempt(
        identifier=(identifier or "").strip().lower()[:120],
        ip_address=(ip_address or get_client_ip())[:64],
        succeeded=bool(succeeded),
        attempted_at=utcnow(),
    )
    db.session.add(attempt)
    db.session.commit()


def clear_failed_attempts(identifier: str, ip_address: str | None = None) -> None:
    """Clear recent failed attempts after a successful login."""
    ip = ip_address or get_client_ip()
    normalized_id = (identifier or "").strip().lower()
    LoginAttempt.query.filter(
        LoginAttempt.succeeded.is_(False),
        db.or_(
            LoginAttempt.identifier == normalized_id,
            LoginAttempt.ip_address == ip,
        ),
    ).delete(synchronize_session=False)
    db.session.commit()


def provision_user_records(
    username: str,
    email: str,
    password: str,
    display_name: str | None = None,
    role: str = "player",
    is_guest: bool = False,
    avatar_key: str = "owl_scholar",
    security_q1: str = "",
    security_a1: str = "",
    security_q2: str = "",
    security_a2: str = "",
) -> User:
    """Create a User along with normalized UserProfile, UserSetting, and UserStreak rows."""
    user = User(
        username=username.strip(),
        email=email.strip().lower(),
        role=role,
        is_active_account=True,
        is_guest=is_guest,
    )
    user.set_password(password)
    if security_q1 and security_a1:
        user.set_security_answers(security_q1, security_a1, security_q2, security_a2)

    db.session.add(user)
    db.session.flush()

    profile = UserProfile(
        user_id=user.id,
        display_name=(display_name or username).strip()[:60],
        avatar_key=avatar_key,
    )
    settings = UserSetting(user_id=user.id)
    streak = UserStreak(user_id=user.id)

    db.session.add_all([profile, settings, streak])
    db.session.commit()
    return user


def create_guest_user() -> User:
    """Create an isolated persistent guest account for instant gameplay."""
    suffix = secrets.token_hex(4)
    username = f"guest_{suffix}"
    email = f"{username}@guest.wordverse.local"
    random_pw = secrets.token_urlsafe(24)
    return provision_user_records(
        username=username,
        email=email,
        password=random_pw,
        display_name=f"Guest {suffix.upper()[:4]}",
        role="guest",
        is_guest=True,
        avatar_key="prism_bot",
    )

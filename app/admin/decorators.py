"""Role-based authorization decorators and admin audit logging helpers."""

from __future__ import annotations

from functools import wraps

from flask import abort, request
from flask_login import current_user, login_required

from app.extensions import db
from app.models import AdminLog
from app.auth.security import get_client_ip


def admin_required(view_func):
    """Require an authenticated active user with role == 'admin'."""

    @wraps(view_func)
    @login_required
    def wrapped(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != "admin":
            abort(403)
        return view_func(*args, **kwargs)

    return wrapped


def log_admin_action(
    action: str,
    target_type: str,
    target_id: str | int | None = None,
    details: str = "",
) -> None:
    """Record an immutable audit entry for an admin action."""
    entry = AdminLog(
        admin_user_id=current_user.id if current_user.is_authenticated else None,
        action=action[:80],
        target_type=target_type[:40],
        target_id=str(target_id)[:40] if target_id is not None else None,
        details=details[:1000],
        ip_address=get_client_ip()[:64],
    )
    db.session.add(entry)
    db.session.commit()

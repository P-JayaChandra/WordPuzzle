"""In-app Notification Center routes."""

from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from app.services.notification_service import NotificationService

notifications_bp = Blueprint("notifications", __name__, url_prefix="/notifications")


@notifications_bp.route("/")
@login_required
def index():
    """Display user's notifications."""
    items = NotificationService.list_for_user(current_user.id)
    return render_template("notifications/index.html", notifications=items)


@notifications_bp.route("/read-all", methods=["POST"])
@login_required
def mark_all_read():
    """Mark all unread notifications as read."""
    count = NotificationService.mark_all_read(current_user.id)
    flash(f"Marked {count} notification(s) as read.", "info")
    return redirect(url_for("notifications.index"))

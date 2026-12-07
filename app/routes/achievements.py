"""Achievements showcase blueprint."""

from __future__ import annotations

from flask import Blueprint, render_template
from flask_login import current_user

from app.models import Achievement, UserAchievement

achievements_bp = Blueprint("achievements", __name__, url_prefix="/achievements")


@achievements_bp.route("/")
def index():
    """Display all WordVerse achievement badges with unlock status."""
    all_badges = Achievement.query.filter_by(is_active=True).order_by(Achievement.xp_reward.asc()).all()
    unlocked_map: dict[int, object] = {}
    if current_user.is_authenticated:
        for ua in UserAchievement.query.filter_by(user_id=current_user.id).all():
            unlocked_map[ua.achievement_id] = ua.unlocked_at

    return render_template(
        "achievements/index.html",
        badges=all_badges,
        unlocked_map=unlocked_map,
    )

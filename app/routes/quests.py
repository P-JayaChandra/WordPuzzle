"""Daily & Weekly Quest routes."""

from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from app.services.notification_service import NotificationService
from app.services.quest_service import QuestService

quests_bp = Blueprint("quests", __name__, url_prefix="/quests")


@quests_bp.route("/")
@login_required
def index():
    """Display active daily and weekly missions with completion progress."""
    items = QuestService.get_user_quests(current_user.id)
    daily_quests = [r for r in items if r["quest"].cadence == "daily"]
    weekly_quests = [r for r in items if r["quest"].cadence == "weekly"]
    return render_template(
        "quests/index.html",
        daily_quests=daily_quests,
        weekly_quests=weekly_quests,
    )


@quests_bp.route("/claim/<int:quest_id>", methods=["POST"])
@login_required
def claim(quest_id: int):
    """Claim XP reward for a completed quest."""
    ok, msg, xp = QuestService.claim_reward(current_user, quest_id)
    if ok:
        NotificationService.push(current_user.id, "Quest Completed!", msg, category="quest")
        flash(msg, "success")
    else:
        flash(msg, "warning")
    return redirect(url_for("quests.index"))

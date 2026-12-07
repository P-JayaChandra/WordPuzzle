"""Leaderboard routes for Global, Weekly, Monthly, and Friends rankings."""

from __future__ import annotations

from flask import Blueprint, render_template, request
from flask_login import current_user

from app.services import LeaderboardService
from app.utils.validators import validate_choice

leaderboard_bp = Blueprint("leaderboard", __name__, url_prefix="/leaderboard")


@leaderboard_bp.route("/")
def index():
    """Display interactive SQLite-backed rankings across periods and metrics."""
    period = validate_choice(
        request.args.get("period", "global"),
        LeaderboardService.VALID_PERIODS,
        "global",
    )
    metric = validate_choice(
        request.args.get("metric", "xp"),
        LeaderboardService.VALID_METRICS,
        "xp",
    )
    uid = current_user.id if current_user.is_authenticated else None
    rows = LeaderboardService.query_rankings(period=period, metric=metric, current_user_id=uid, limit=50)

    my_rank = None
    if uid is not None:
        my_rank = next((r for r in rows if r.user_id == uid), None)

    return render_template(
        "leaderboard/index.html",
        rows=rows,
        period=period,
        metric=metric,
        my_rank=my_rank,
    )

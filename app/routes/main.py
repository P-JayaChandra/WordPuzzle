"""Main navigation routes: landing, dashboard, games hub, about, help, and locale switcher."""

from __future__ import annotations

from flask import Blueprint, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.models import Announcement, Game, GameScore, User, Word
from app.models.user import utcnow
from app.services import AnalyticsService

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def landing():
    """Public landing page highlighting all 8 games and platform features."""
    games = Game.query.filter_by(is_active=True).order_by(Game.sort_order.asc()).all()
    stats = {
        "total_words": Word.query.filter_by(is_active=True).count(),
        "total_players": User.query.filter_by(is_guest=False).count(),
        "total_rounds": GameScore.query.count(),
        "total_games": len(games),
    }
    announcements = (
        Announcement.query.filter(
            Announcement.is_active.is_(True),
            db.or_(Announcement.expires_at.is_(None), Announcement.expires_at >= utcnow()),
        )
        .order_by(Announcement.created_at.desc())
        .limit(2)
        .all()
    )
    return render_template(
        "main/landing.html",
        games=games,
        stats=stats,
        announcements=announcements,
    )


@main_bp.route("/dashboard")
@login_required
def dashboard():
    """Personalized player gaming dashboard."""
    data = AnalyticsService.get_user_dashboard_data(current_user)
    return render_template("main/dashboard.html", data=data)


@main_bp.route("/games")
def games_hub():
    """Game selection page showcasing all 8 puzzle modes with difficulty & mode selectors."""
    games = Game.query.filter_by(is_active=True).order_by(Game.sort_order.asc()).all()
    return render_template("main/games_hub.html", games=games)


@main_bp.route("/about")
def about():
    """About WordVerse platform architecture and offline philosophy."""
    total_words = Word.query.filter_by(is_active=True).count()
    return render_template("main/about.html", total_words=total_words)


@main_bp.route("/help")
def help_rules():
    """Help, accessibility shortcuts, scoring guide, and rules for all 8 games."""
    games = Game.query.filter_by(is_active=True).order_by(Game.sort_order.asc()).all()
    return render_template("main/help.html", games=games)


@main_bp.route("/locale/<lang>")
def set_locale(lang: str):
    """Switch active interface locale (en, es, fr) offline."""
    cleaned = (lang or "en").strip().lower()
    if cleaned not in {"en", "es", "fr", "de", "pt"}:
        cleaned = "en"
    session["locale"] = cleaned
    if current_user.is_authenticated and current_user.settings:
        current_user.settings.locale = cleaned
        db.session.commit()
    referrer = request.referrer
    if referrer and referrer.startswith(request.host_url):
        return redirect(referrer)
    return redirect(url_for("main.landing"))

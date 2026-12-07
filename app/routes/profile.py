"""User profile, editing, friend management, and account settings blueprint."""

from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.auth.avatar_catalog import AVATAR_CATALOG, is_valid_avatar
from app.extensions import db
from app.models import Friendship, Game, GameScore, GameStatistic, User
from app.services import XPService
from app.services.chart_service import ChartService
from app.utils.validators import VALID_DIFFICULTIES, clamp_int, validate_choice

profile_bp = Blueprint("profile", __name__, url_prefix="/profile")


@profile_bp.route("/")
@login_required
def view():
    """Display user's profile, personal bests per game, stats, and friends."""
    profile = current_user.profile
    xp_progress = XPService.get_progress(profile.xp if profile else 0)
    per_game_stats = (
        db.session.query(GameStatistic, Game)
        .join(Game, Game.id == GameStatistic.game_id)
        .filter(GameStatistic.user_id == current_user.id)
        .order_by(Game.sort_order.asc())
        .all()
    )
    recent_history = (
        db.session.query(GameScore, Game)
        .join(Game, Game.id == GameScore.game_id)
        .filter(GameScore.user_id == current_user.id)
        .order_by(GameScore.created_at.desc())
        .limit(12)
        .all()
    )

    friend_links = Friendship.query.filter(
        Friendship.status == "accepted",
        db.or_(Friendship.user_id == current_user.id, Friendship.friend_id == current_user.id),
    ).all()
    friend_ids = [
        link.friend_id if link.user_id == current_user.id else link.user_id
        for link in friend_links
    ]
    friends = User.query.filter(User.id.in_(friend_ids)).all() if friend_ids else []

    xp_chart = ChartService.user_xp_timeseries(current_user.id, days=14)
    return render_template(
        "profile/view.html",
        profile=profile,
        xp_progress=xp_progress,
        per_game_stats=per_game_stats,
        recent_history=recent_history,
        friends=friends,
        xp_chart=xp_chart,
    )


@profile_bp.route("/edit", methods=["GET", "POST"])
@login_required
def edit():
    """Edit display name, bio, country, and local SVG avatar."""
    profile = current_user.profile
    if request.method == "POST":
        display_name = (request.form.get("display_name") or "").strip()[:60]
        bio = (request.form.get("bio") or "").strip()[:400]
        country = (request.form.get("country") or "Global").strip()[:60]
        avatar_key = (request.form.get("avatar_key") or "owl_scholar").strip()

        if not display_name or len(display_name) < 2:
            flash("Display name must be at least 2 characters.", "danger")
            return render_template(
                "profile/edit.html", profile=profile, avatars=AVATAR_CATALOG
            ), 400

        profile.display_name = display_name
        profile.bio = bio
        profile.country = country or "Global"
        if is_valid_avatar(avatar_key):
            profile.avatar_key = avatar_key
        db.session.commit()
        flash("Profile updated successfully.", "success")
        return redirect(url_for("profile.view"))

    return render_template("profile/edit.html", profile=profile, avatars=AVATAR_CATALOG)


@profile_bp.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    """Update gameplay, audio, accessibility, and localization settings."""
    user_settings = current_user.settings
    if request.method == "POST":
        user_settings.sound_enabled = request.form.get("sound_enabled") == "on"
        user_settings.sound_volume = clamp_int(request.form.get("sound_volume"), 0, 100, 70)
        user_settings.preferred_difficulty = validate_choice(
            request.form.get("preferred_difficulty", "intermediate"),
            VALID_DIFFICULTIES,
            "intermediate",
        )
        loc = (request.form.get("locale") or "en").strip().lower()
        user_settings.locale = loc if loc in {"en", "es", "fr", "de", "pt"} else "en"
        user_settings.high_contrast = request.form.get("high_contrast") == "on"
        user_settings.reduced_motion = request.form.get("reduced_motion") == "on"
        user_settings.large_tiles = request.form.get("large_tiles") == "on"
        user_settings.keyboard_hints = request.form.get("keyboard_hints") == "on"
        user_settings.show_timer = request.form.get("show_timer") == "on"
        user_settings.profile_public = request.form.get("profile_public") == "on"
        db.session.commit()
        flash("Preferences saved.", "success")
        return redirect(url_for("profile.settings"))

    return render_template(
        "profile/settings.html",
        settings=user_settings,
        difficulties=VALID_DIFFICULTIES,
    )


@profile_bp.route("/friends", methods=["POST"])
@login_required
def manage_friends():
    """Add or remove a friend connection by username for the Friends Leaderboard."""
    action = request.form.get("action", "add")
    if action == "add":
        target_username = (request.form.get("username") or "").strip()
        target = User.query.filter(
            db.func.lower(User.username) == target_username.lower(),
            User.is_guest.is_(False),
        ).first()
        if target is None:
            flash("No registered player found with that username.", "warning")
        elif target.id == current_user.id:
            flash("You cannot add yourself as a friend.", "warning")
        else:
            existing = Friendship.query.filter(
                db.or_(
                    db.and_(Friendship.user_id == current_user.id, Friendship.friend_id == target.id),
                    db.and_(Friendship.user_id == target.id, Friendship.friend_id == current_user.id),
                )
            ).first()
            if existing:
                flash(f"{target.username} is already in your friends list.", "info")
            else:
                db.session.add(
                    Friendship(user_id=current_user.id, friend_id=target.id, status="accepted")
                )
                db.session.commit()
                flash(f"Added {target.username} to your friends!", "success")
    elif action == "remove":
        friend_id = clamp_int(request.form.get("friend_id"), 1, 10_000_000, 0)
        Friendship.query.filter(
            db.or_(
                db.and_(Friendship.user_id == current_user.id, Friendship.friend_id == friend_id),
                db.and_(Friendship.user_id == friend_id, Friendship.friend_id == current_user.id),
            )
        ).delete(synchronize_session=False)
        db.session.commit()
        flash("Friend removed.", "info")

    return redirect(url_for("profile.view"))

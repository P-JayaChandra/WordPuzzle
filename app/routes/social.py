"""Authenticated community hub routes for friends, clubs, and the activity feed."""
from __future__ import annotations

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.models import Friendship, User, WordClub, WordClubMember, WordClubPost
from app.services.social_service import SocialError, SocialService

social_bp = Blueprint("social", __name__, url_prefix="/community")


@social_bp.get("/")
@login_required
def index():
    """Render the player's social dashboard."""
    friend_ids = SocialService.friend_ids(current_user.id)
    friends = User.query.filter(User.id.in_(friend_ids)).order_by(User.username.asc()).all() if friend_ids else []
    incoming = SocialService.incoming_requests(current_user.id)
    outgoing = SocialService.outgoing_requests(current_user.id)
    clubs = SocialService.list_clubs(current_user.id)
    memberships = {
        item.club_id for item in WordClubMember.query.filter_by(user_id=current_user.id).all()
    }
    term = (request.args.get("q") or "").strip()
    players = SocialService.search_players(current_user.id, term) if term else []
    return render_template(
        "social/index.html",
        friends=friends,
        incoming=incoming,
        outgoing=outgoing,
        clubs=clubs,
        memberships=memberships,
        players=players,
        term=term,
        feed=SocialService.activity_feed(current_user.id),
    )


@social_bp.post("/friends/request/<int:target_id>")
@login_required
def friend_request(target_id: int):
    try:
        SocialService.request_friend(current_user.id, target_id)
        flash("Friend request sent.", "success")
    except SocialError as exc:
        flash(str(exc), "warning")
    return redirect(url_for("social.index"))


@social_bp.post("/friends/respond/<int:request_id>")
@login_required
def friend_respond(request_id: int):
    accept = request.form.get("decision") == "accept"
    try:
        SocialService.respond_friend(current_user.id, request_id, accept)
        flash("Friend request updated.", "success")
    except SocialError as exc:
        flash(str(exc), "warning")
    return redirect(url_for("social.index"))


@social_bp.post("/friends/remove/<int:friend_id>")
@login_required
def friend_remove(friend_id: int):
    SocialService.remove_friend(current_user.id, friend_id)
    flash("Friend connection removed.", "info")
    return redirect(url_for("social.index"))


@social_bp.post("/clubs/create")
@login_required
def club_create():
    try:
        club = SocialService.create_club(
            current_user.id,
            request.form.get("name", ""),
            request.form.get("description", ""),
            request.form.get("visibility", "public"),
            request.form.get("member_limit", 50),
        )
        flash(f"Your club “{club.name}” is ready. Join code: {club.join_code}", "success")
        return redirect(url_for("social.club_detail", slug=club.slug))
    except (SocialError, TypeError, ValueError) as exc:
        flash(str(exc), "warning")
        return redirect(url_for("social.index"))


@social_bp.post("/clubs/join/<int:club_id>")
@login_required
def club_join(club_id: int):
    try:
        club = SocialService.join_club(current_user.id, club_id, request.form.get("join_code"))
        flash(f"Welcome to {club.name}.", "success")
    except SocialError as exc:
        flash(str(exc), "warning")
    return redirect(url_for("social.index"))


@social_bp.post("/clubs/join-code")
@login_required
def club_join_code():
    code = (request.form.get("join_code") or "").strip().upper()
    club = WordClub.query.filter_by(join_code=code, visibility="private").first()
    if club is None:
        flash("That private club code was not found.", "warning")
        return redirect(url_for("social.index"))
    try:
        SocialService.join_club(current_user.id, club.id, code)
        flash(f"Welcome to {club.name}.", "success")
        return redirect(url_for("social.club_detail", slug=club.slug))
    except SocialError as exc:
        flash(str(exc), "warning")
        return redirect(url_for("social.index"))


@social_bp.get("/clubs/<slug>")
@login_required
def club_detail(slug: str):
    club = WordClub.query.filter_by(slug=slug).first_or_404()
    membership = WordClubMember.query.filter_by(club_id=club.id, user_id=current_user.id).first()
    if membership is None:
        abort(403)
    posts = WordClubPost.query.filter_by(club_id=club.id).order_by(
        WordClubPost.created_at.desc()
    ).limit(80).all()
    return render_template("social/club.html", club=club, membership=membership, posts=posts)


@social_bp.post("/clubs/<slug>/post")
@login_required
def club_post(slug: str):
    club = WordClub.query.filter_by(slug=slug).first_or_404()
    try:
        SocialService.create_post(current_user.id, club.id, request.form.get("body", ""))
        flash("Post published.", "success")
    except SocialError as exc:
        flash(str(exc), "warning")
    return redirect(url_for("social.club_detail", slug=slug))


@social_bp.post("/clubs/<slug>/leave")
@login_required
def club_leave(slug: str):
    club = WordClub.query.filter_by(slug=slug).first_or_404()
    try:
        SocialService.leave_club(current_user.id, club.id)
        flash("You left the club.", "info")
        return redirect(url_for("social.index"))
    except SocialError as exc:
        flash(str(exc), "warning")
        return redirect(url_for("social.club_detail", slug=slug))

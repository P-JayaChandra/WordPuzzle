"""Offline Multi-Round Tournament routes."""

from __future__ import annotations

import json

from flask import Blueprint, abort, flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from app.models import Game, Tournament, TournamentEntry
from app.services.tournament_service import TournamentService

tournaments_bp = Blueprint("tournaments", __name__, url_prefix="/tournaments")


@tournaments_bp.route("/")
def index():
    """List active and upcoming WordVerse tournaments."""
    TournamentService.sync_default_tournaments()
    items = Tournament.query.order_by(Tournament.created_at.desc()).all()
    parsed = []
    for t in items:
        try:
            rounds = json.loads(t.rounds_json or "[]")
        except (json.JSONDecodeError, TypeError):
            rounds = []
        joined = False
        if current_user.is_authenticated:
            joined = (
                TournamentEntry.query.filter_by(tournament_id=t.id, user_id=current_user.id).first()
                is not None
            )
        parsed.append({"tournament": t, "rounds": rounds, "joined": joined, "count": len(t.entries)})
    return render_template("tournaments/index.html", items=parsed)


@tournaments_bp.route("/<int:tournament_id>")
def detail(tournament_id: int):
    """Display tournament rounds, standings, and launch links."""
    t = db_get_or_404(tournament_id)
    rounds_slugs = json.loads(t.rounds_json or "[]")
    games = {g.slug: g for g in Game.query.filter(Game.slug.in_(rounds_slugs)).all()}
    round_games = [games[s] for s in rounds_slugs if s in games]
    standings = TournamentService.get_standings(t.id)
    my_entry = (
        TournamentEntry.query.filter_by(tournament_id=t.id, user_id=current_user.id).first()
        if current_user.is_authenticated
        else None
    )
    completed_slugs = json.loads(my_entry.completed_slugs_json or "[]") if my_entry else []
    return render_template(
        "tournaments/detail.html",
        tournament=t,
        round_games=round_games,
        standings=standings,
        my_entry=my_entry,
        completed_slugs=completed_slugs,
    )


@tournaments_bp.route("/<int:tournament_id>/join", methods=["POST"])
@login_required
def join(tournament_id: int):
    """Enroll current player into an open tournament."""
    entry = TournamentService.join_tournament(tournament_id, current_user.id)
    if entry is None:
        flash("Unable to join this tournament.", "warning")
    else:
        flash("Enrolled in tournament! Complete each arena round to climb the bracket.", "success")
    return redirect(url_for("tournaments.detail", tournament_id=tournament_id))


def db_get_or_404(tournament_id: int) -> Tournament:
    from app.extensions import db

    obj = db.session.get(Tournament, tournament_id)
    if obj is None:
        abort(404)
    return obj

"""Local Pass-and-Play Duel routes."""

from __future__ import annotations

import json
import random
import secrets

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.games import get_engine
from app.models import Game, GameSession, LocalDuel
from app.utils.validators import VALID_DIFFICULTIES, clamp_int, validate_choice

duel_bp = Blueprint("duel", __name__, url_prefix="/duel")

DUEL_GAMES = ("wordle", "anagram", "word_scramble", "vocab_quiz", "spelling")


@duel_bp.route("/", methods=["GET", "POST"])
@login_required
def index():
    """Create or view local two-player pass-and-play duels."""
    if request.method == "POST":
        p1 = (request.form.get("player1_name") or current_user.profile.display_name).strip()[:50]
        p2 = (request.form.get("player2_name") or "Challenger").strip()[:50]
        slug = validate_choice(request.form.get("game_slug", "wordle"), DUEL_GAMES, "wordle")
        diff = validate_choice(request.form.get("difficulty", "intermediate"), VALID_DIFFICULTIES, "intermediate")

        if not p1 or not p2:
            flash("Both player names are required.", "danger")
            return redirect(url_for("duel.index"))

        duel = LocalDuel(
            duel_code=secrets.token_hex(4).upper(),
            host_user_id=current_user.id,
            player1_name=p1,
            player2_name=p2,
            game_slug=slug,
            difficulty=diff,
            seed_value=random.randint(10000, 9999999),
        )
        db.session.add(duel)
        db.session.commit()
        flash(f"Created Local Duel #{duel.duel_code}!", "success")
        return redirect(url_for("duel.detail", duel_code=duel.duel_code))

    duels = (
        LocalDuel.query.filter_by(host_user_id=current_user.id)
        .order_by(LocalDuel.created_at.desc())
        .limit(15)
        .all()
    )
    return render_template(
        "duel/index.html",
        duels=duels,
        duel_games=DUEL_GAMES,
        difficulties=VALID_DIFFICULTIES,
    )


@duel_bp.route("/<duel_code>")
@login_required
def detail(duel_code: str):
    """View duel scorecard and launch Player 1 or Player 2's deterministic turn."""
    duel = LocalDuel.query.filter_by(duel_code=duel_code.upper(), host_user_id=current_user.id).first()
    if duel is None:
        abort(404)
    return render_template("duel/detail.html", duel=duel)


@duel_bp.route("/<duel_code>/turn/<int:player_num>", methods=["POST"])
@login_required
def start_turn(duel_code: str, player_num: int):
    """Launch a GameSession using the duel's shared deterministic seed."""
    duel = LocalDuel.query.filter_by(duel_code=duel_code.upper(), host_user_id=current_user.id).first()
    if duel is None or player_num not in (1, 2):
        abort(404)

    engine = get_engine(duel.game_slug)
    game = Game.query.filter_by(slug=duel.game_slug, is_active=True).first()
    if engine is None or game is None:
        abort(404)

    rng = random.Random(duel.seed_value)
    state, used_words, time_limit = engine.create_initial_state(
        difficulty=duel.difficulty,
        mode="practice",
        exclude_words=set(),
        rng=rng,
    )
    sess = GameSession(
        session_token=secrets.token_hex(16),
        user_id=current_user.id,
        game_id=game.id,
        mode="practice",
        difficulty=duel.difficulty,
        status="active",
        state_json=json.dumps(state),
        time_limit_seconds=time_limit,
        seed_words_json=json.dumps(used_words),
    )
    db.session.add(sess)
    db.session.commit()
    return redirect(
        url_for(
            "games.play_game",
            slug=game.slug,
            resume=sess.session_token,
            duel_code=duel.duel_code,
            duel_player=player_num,
        )
    )


@duel_bp.route("/<duel_code>/record", methods=["POST"])
@login_required
def record_score(duel_code: str):
    """Record a player's turn score and advance turn or declare duel winner."""
    duel = LocalDuel.query.filter_by(duel_code=duel_code.upper(), host_user_id=current_user.id).first()
    if duel is None:
        abort(404)

    pnum = clamp_int(request.form.get("player_num"), 1, 2, 1)
    score = clamp_int(request.form.get("score"), 0, 100000, 0)
    elapsed = clamp_int(request.form.get("duration_seconds"), 0, 86400, 0)

    if pnum == 1:
        duel.player1_score = score
        duel.player1_time = elapsed
        duel.current_turn = 2
    else:
        duel.player2_score = score
        duel.player2_time = elapsed
        duel.status = "completed"
        if duel.player1_score > duel.player2_score:
            duel.winner_name = duel.player1_name
        elif duel.player2_score > duel.player1_score:
            duel.winner_name = duel.player2_name
        elif duel.player1_time <= duel.player2_time:
            duel.winner_name = duel.player1_name
        else:
            duel.winner_name = duel.player2_name

    db.session.commit()
    flash("Duel score recorded!", "success")
    return redirect(url_for("duel.detail", duel_code=duel.duel_code))

"""Custom Puzzle Creator Studio routes."""

from __future__ import annotations

import json
import secrets

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.games import get_engine
from app.models import CustomPuzzle, Game, GameSession
from app.utils.validators import VALID_DIFFICULTIES, is_valid_word_token, sanitize_word, validate_choice
from app.word_engine import WordValidator

studio_bp = Blueprint("studio", __name__, url_prefix="/studio")

STUDIO_GAMES = ("wordle", "word_search", "anagram", "word_scramble")


@studio_bp.route("/", methods=["GET", "POST"])
@login_required
def index():
    """Browse community custom puzzles or create a brand-new offline custom puzzle."""
    if request.method == "POST":
        title = (request.form.get("title") or "").strip()[:100]
        description = (request.form.get("description") or "").strip()[:300]
        game_slug = validate_choice(request.form.get("game_slug", "wordle"), STUDIO_GAMES, "wordle")
        difficulty = validate_choice(
            request.form.get("difficulty", "intermediate"),
            VALID_DIFFICULTIES,
            "intermediate",
        )
        raw_words = (request.form.get("words") or "").replace("\n", ",").split(",")
        cleaned_words = []
        for token in raw_words:
            w = sanitize_word(token)
            if is_valid_word_token(w, min_len=4, max_len=12) and w not in cleaned_words:
                cleaned_words.append(w)

        if not title or len(title) < 3:
            flash("Puzzle title must be at least 3 characters.", "danger")
            return redirect(url_for("studio.index"))

        if game_slug == "wordle":
            cleaned_words = [w for w in cleaned_words if len(w) == 5]
            if not cleaned_words or not WordValidator.is_known_word(cleaned_words[0], min_length=5):
                flash("Custom Wordle puzzles require a valid 5-letter dictionary word.", "danger")
                return redirect(url_for("studio.index"))
            cleaned_words = cleaned_words[:1]
        elif len(cleaned_words) < 3:
            flash("Please provide at least 3 valid words (4–12 letters) separated by commas.", "danger")
            return redirect(url_for("studio.index"))

        puzzle = CustomPuzzle(
            creator_id=current_user.id,
            game_slug=game_slug,
            title=title,
            description=description,
            difficulty=difficulty,
            words_json=json.dumps(cleaned_words[:10]),
            is_public=request.form.get("is_public") == "on",
        )
        db.session.add(puzzle)
        db.session.commit()
        flash(f"Published custom puzzle '{title}'!", "success")
        return redirect(url_for("studio.index"))

    puzzles = (
        CustomPuzzle.query.filter(
            db.or_(CustomPuzzle.is_public.is_(True), CustomPuzzle.creator_id == current_user.id)
        )
        .order_by(CustomPuzzle.created_at.desc())
        .limit(40)
        .all()
    )
    return render_template(
        "studio/index.html",
        puzzles=puzzles,
        studio_games=STUDIO_GAMES,
        difficulties=VALID_DIFFICULTIES,
    )


@studio_bp.route("/play/<int:puzzle_id>")
@login_required
def play_custom(puzzle_id: int):
    """Instantiate a GameSession seeded by a custom puzzle and launch the arena."""
    puzzle = db.session.get(CustomPuzzle, puzzle_id)
    if puzzle is None or (not puzzle.is_public and puzzle.creator_id != current_user.id):
        abort(404)

    engine = get_engine(puzzle.game_slug)
    game = Game.query.filter_by(slug=puzzle.game_slug, is_active=True).first()
    if engine is None or game is None:
        abort(404)

    words = json.loads(puzzle.words_json or "[]")
    state, used_words, time_limit = engine.create_initial_state(
        difficulty=puzzle.difficulty,
        mode="practice",
        exclude_words=set(),
        seed_words=words,
    )

    sess = GameSession(
        session_token=secrets.token_hex(16),
        user_id=current_user.id,
        game_id=game.id,
        mode="practice",
        difficulty=puzzle.difficulty,
        status="active",
        state_json=json.dumps(state),
        time_limit_seconds=time_limit,
        seed_words_json=json.dumps(used_words),
    )
    puzzle.plays_count += 1
    db.session.add(sess)
    db.session.commit()
    return redirect(url_for("games.play_game", slug=game.slug, resume=sess.session_token))

"""Game interface routes and local JSON gameplay endpoints for all 8 engines."""

from __future__ import annotations

import json
import secrets

from flask import Blueprint, abort, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_user

from app.auth.security import create_guest_user
from app.extensions import db
from app.games import get_engine
from app.models import Game, GameSession, GameStatistic
from app.models.user import utcnow
from app.services import AnalyticsService, StreakService
from app.utils.validators import VALID_DIFFICULTIES, VALID_MODES, clamp_int, validate_choice
from app.word_engine import WordValidator

games_bp = Blueprint("games", __name__)


def _ensure_player() -> None:
    """Automatically provision a persistent SQLite guest user if visitor starts a game directly."""
    if not current_user.is_authenticated:
        guest = create_guest_user()
        guest.last_login_at = utcnow()
        db.session.commit()
        login_user(guest)


@games_bp.route("/play/<slug>")
def play_game(slug: str):
    """Render the dedicated game interface for one of the 8 WordVerse modes."""
    _ensure_player()
    engine = get_engine(slug)
    game = Game.query.filter_by(slug=slug, is_active=True).first()
    if engine is None or game is None:
        abort(404)

    default_diff = (
        current_user.settings.preferred_difficulty
        if current_user.is_authenticated and current_user.settings
        else "intermediate"
    )
    difficulty = validate_choice(request.args.get("difficulty", default_diff), VALID_DIFFICULTIES, default_diff)
    mode = validate_choice(request.args.get("mode", "practice"), VALID_MODES, "practice")
    resume_token = (request.args.get("resume") or "").strip()

    personal_best = GameStatistic.query.filter_by(
        user_id=current_user.id, game_id=game.id
    ).first()

    template_name = f"games/{slug}.html"
    return render_template(
        template_name,
        game=game,
        meta=engine.metadata,
        difficulty=difficulty,
        mode=mode,
        resume_token=resume_token,
        personal_best=personal_best,
    )


@games_bp.route("/api/games/<slug>/start", methods=["POST"])
def api_start_game(slug: str):
    """Start a brand-new game session or resume a matching active/paused session."""
    _ensure_player()
    engine = get_engine(slug)
    game = Game.query.filter_by(slug=slug, is_active=True).first()
    if engine is None or game is None:
        return jsonify({"ok": False, "error": "Game not found."}), 404

    payload = request.get_json(silent=True) or {}
    resume_token = (payload.get("resume_token") or "").strip()
    if resume_token:
        existing = GameSession.query.filter_by(
            session_token=resume_token, user_id=current_user.id, game_id=game.id
        ).first()
        if existing and existing.status in {"active", "paused"}:
            existing.status = "active"
            existing.paused_at = None
            db.session.commit()
            state = engine.load_state(existing)
            return jsonify(
                {
                    "ok": True,
                    "session_token": existing.session_token,
                    "difficulty": existing.difficulty,
                    "mode": existing.mode,
                    "elapsed_seconds": existing.elapsed_seconds,
                    "time_limit_seconds": existing.time_limit_seconds,
                    "state": engine.public_state(state),
                }
            )

    default_diff = (
        current_user.settings.preferred_difficulty if current_user.settings else "intermediate"
    )
    difficulty = validate_choice(payload.get("difficulty", default_diff), VALID_DIFFICULTIES, default_diff)
    mode = validate_choice(payload.get("mode", "practice"), VALID_MODES, "practice")

    seed_words = None
    challenge_date = None
    rng = None
    if mode in {"daily", "weekly"}:
        challenge = StreakService.get_or_create_challenge(game, mode)
        challenge_date = challenge.challenge_date
        difficulty = challenge.difficulty
        try:
            seed_payload = json.loads(challenge.seed_payload_json or "{}")
            seed_words = seed_payload.get("words")
        except (json.JSONDecodeError, TypeError):
            seed_words = None
        rng = StreakService.deterministic_rng(game.slug, challenge_date, mode)

    exclude_words = WordValidator.recent_user_words(current_user.id, game.id)
    state, used_words, time_limit = engine.create_initial_state(
        difficulty=difficulty,
        mode=mode,
        exclude_words=exclude_words,
        seed_words=seed_words,
        rng=rng,
    )

    session_obj = GameSession(
        session_token=secrets.token_hex(16),
        user_id=current_user.id,
        game_id=game.id,
        mode=mode,
        difficulty=difficulty,
        status="active",
        state_json=json.dumps(state),
        hints_used=0,
        attempts_made=0,
        elapsed_seconds=0,
        time_limit_seconds=time_limit,
        challenge_date=challenge_date,
        seed_words_json=json.dumps(used_words),
    )
    db.session.add(session_obj)
    db.session.commit()

    return jsonify(
        {
            "ok": True,
            "session_token": session_obj.session_token,
            "difficulty": difficulty,
            "mode": mode,
            "elapsed_seconds": 0,
            "time_limit_seconds": time_limit,
            "state": engine.public_state(state),
        }
    )


@games_bp.route("/api/games/session/<token>/action", methods=["POST"])
def api_game_action(token: str):
    """Apply a move, guess, hint, or submission to an active game session."""
    _ensure_player()
    session_obj = GameSession.query.filter_by(
        session_token=token, user_id=current_user.id
    ).first()
    if session_obj is None:
        return jsonify({"ok": False, "error": "Game session not found."}), 404
    if session_obj.status == "paused":
        session_obj.status = "active"
        session_obj.paused_at = None
    if session_obj.status not in {"active"}:
        return jsonify({"ok": False, "error": "This game session has already concluded."}), 400

    game = session_obj.game
    engine = get_engine(game.slug)
    if engine is None:
        return jsonify({"ok": False, "error": "Game engine unavailable."}), 500

    payload = request.get_json(silent=True) or {}
    action = str(payload.get("action", "")).strip().lower()
    elapsed = clamp_int(payload.get("elapsed_seconds"), 0, 86400, session_obj.elapsed_seconds)
    session_obj.elapsed_seconds = max(session_obj.elapsed_seconds, elapsed)

    state = engine.load_state(session_obj)
    result = engine.process_action(
        state=state,
        action=action,
        payload=payload,
        difficulty=session_obj.difficulty,
        elapsed_seconds=session_obj.elapsed_seconds,
    )

    if not result.get("ok"):
        engine.save_state(session_obj, state)
        db.session.commit()
        return jsonify(result), 400

    session_obj.attempts_made += 1
    session_obj.hints_used = int(state.get("hints_used", session_obj.hints_used))
    engine.save_state(session_obj, state)

    completion_summary = None
    if result.get("finished"):
        completion_summary = AnalyticsService.record_game_completion(
            user=current_user,
            game=game,
            session_obj=session_obj,
            won=bool(result.get("won")),
            score=int(state.get("score", 0)),
            accuracy=float(state.get("accuracy", 0.0)),
            hints_used=int(state.get("hints_used", 0)),
            duration_seconds=session_obj.elapsed_seconds,
        )
    else:
        db.session.commit()

    return jsonify(
        {
            **result,
            "state": engine.public_state(state, reveal_solution=bool(result.get("finished"))),
            "completion": completion_summary,
        }
    )


@games_bp.route("/api/games/session/<token>/pause", methods=["POST"])
def api_pause_game(token: str):
    """Pause an active game session and persist elapsed time."""
    _ensure_player()
    session_obj = GameSession.query.filter_by(
        session_token=token, user_id=current_user.id
    ).first()
    if session_obj is None:
        return jsonify({"ok": False, "error": "Session not found."}), 404
    if session_obj.status not in {"active", "paused"}:
        return jsonify({"ok": False, "error": "Cannot pause a finished game."}), 400

    payload = request.get_json(silent=True) or {}
    elapsed = clamp_int(payload.get("elapsed_seconds"), 0, 86400, session_obj.elapsed_seconds)
    session_obj.elapsed_seconds = max(session_obj.elapsed_seconds, elapsed)
    session_obj.status = "paused"
    session_obj.paused_at = utcnow()
    db.session.commit()
    return jsonify({"ok": True, "status": "paused", "elapsed_seconds": session_obj.elapsed_seconds})


@games_bp.route("/api/games/session/<token>/resume", methods=["POST"])
def api_resume_game(token: str):
    """Resume a paused game session."""
    _ensure_player()
    session_obj = GameSession.query.filter_by(
        session_token=token, user_id=current_user.id
    ).first()
    if session_obj is None:
        return jsonify({"ok": False, "error": "Session not found."}), 404
    if session_obj.status not in {"active", "paused"}:
        return jsonify({"ok": False, "error": "Cannot resume a finished game."}), 400

    session_obj.status = "active"
    session_obj.paused_at = None
    db.session.commit()
    return jsonify({"ok": True, "status": "active", "elapsed_seconds": session_obj.elapsed_seconds})


@games_bp.route("/api/games/session/<token>/timeout", methods=["POST"])
def api_timeout_game(token: str):
    """Finalize an active session as lost when the countdown timer reaches 0."""
    _ensure_player()
    session_obj = GameSession.query.filter_by(
        session_token=token, user_id=current_user.id
    ).first()
    if session_obj is None:
        return jsonify({"ok": False, "error": "Session not found."}), 404
    if session_obj.status not in {"active", "paused"}:
        return jsonify({"ok": False, "error": "Session already ended."}), 400

    game = session_obj.game
    engine = get_engine(game.slug)
    if engine is None:
        return jsonify({"ok": False, "error": "Engine unavailable."}), 500

    state = engine.load_state(session_obj)
    state["finished"] = True
    state["won"] = False
    engine.save_state(session_obj, state)
    session_obj.elapsed_seconds = session_obj.time_limit_seconds

    completion_summary = AnalyticsService.record_game_completion(
        user=current_user,
        game=game,
        session_obj=session_obj,
        won=False,
        score=int(state.get("score", 0)),
        accuracy=float(state.get("accuracy", 0.0)),
        hints_used=int(state.get("hints_used", 0)),
        duration_seconds=session_obj.elapsed_seconds,
    )
    return jsonify(
        {
            "ok": True,
            "finished": True,
            "won": False,
            "message": "Time expired!",
            "state": engine.public_state(state, reveal_solution=True),
            "completion": completion_summary,
        }
    )

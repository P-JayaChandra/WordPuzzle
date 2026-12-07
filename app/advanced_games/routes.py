"""Browser routes for the offline Arcade Plus mini-game collection."""
from __future__ import annotations

import json
import secrets
import time

from flask import Blueprint, jsonify, render_template, request, session

from app.advanced_games.engine import (
    ArcadeError, GAME_CATALOG, create_round, evaluate_answer, make_hint, score_round,
)
from app.extensions import db
from app.models import ArcadePlusRound

arcade_plus_bp = Blueprint("arcade_plus", __name__, url_prefix="/arcade-plus")
_TOKEN_KEY = "wordverse_arcade_plus_token"


def _load_round():
    token = session.get(_TOKEN_KEY)
    if not token:
        return None
    return ArcadePlusRound.query.filter_by(round_token=token).first()


@arcade_plus_bp.get("/")
def index():
    return render_template("advanced_games/index.html", catalog=GAME_CATALOG)


@arcade_plus_bp.post("/api/start")
def start_round():
    payload = request.get_json(silent=True) or {}
    game = str(payload.get("game", ""))
    difficulty = str(payload.get("difficulty", "intermediate"))
    try:
        puzzle = create_round(game, difficulty)
    except ArcadeError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400

    previous = _load_round()
    if previous is not None:
        db.session.delete(previous)
    token = secrets.token_hex(24)
    state = {
        "puzzle": puzzle,
        "difficulty": difficulty,
        "hints_used": 0,
        "streak": 0,
        "started_at": time.time(),
        "round_id": secrets.token_hex(8),
    }
    record = ArcadePlusRound(round_token=token, state_json=json.dumps(state))
    db.session.add(record)
    db.session.commit()
    session[_TOKEN_KEY] = token
    public = {key: value for key, value in puzzle.items() if key not in {"answer", "explanation"}}
    return jsonify({"ok": True, "round_id": state["round_id"], "puzzle": public})


@arcade_plus_bp.post("/api/answer")
def submit_answer():
    record = _load_round()
    if record is None:
        return jsonify({"ok": False, "error": "Start a new round first."}), 409
    state = json.loads(record.state_json or "{}")
    if not isinstance(state.get("puzzle"), dict):
        return jsonify({"ok": False, "error": "The active round is invalid. Start a new round."}), 409

    payload = request.get_json(silent=True) or {}
    result = evaluate_answer(state["puzzle"], payload.get("answer"))
    elapsed = int(max(0, time.time() - float(state.get("started_at", time.time()))))
    if result["correct"]:
        state["streak"] = min(20, int(state.get("streak", 0)) + 1)
    else:
        state["streak"] = 0
    result["score"] = score_round(
        result["correct"], elapsed, state["difficulty"],
        int(state.get("hints_used", 0)), int(state.get("streak", 0)),
    )
    if result["correct"] and state["puzzle"].get("explanation"):
        result["explanation"] = state["puzzle"]["explanation"]
    record.state_json = json.dumps(state)
    db.session.commit()
    return jsonify({"ok": True, **result})


@arcade_plus_bp.post("/api/hint")
def get_hint():
    record = _load_round()
    if record is None:
        return jsonify({"ok": False, "error": "Start a new round first."}), 409
    state = json.loads(record.state_json or "{}")
    if not isinstance(state.get("puzzle"), dict):
        return jsonify({"ok": False, "error": "The active round is invalid. Start a new round."}), 409
    state["hints_used"] = min(3, int(state.get("hints_used", 0)) + 1)
    hint = make_hint(state["puzzle"], state["hints_used"])
    record.state_json = json.dumps(state)
    db.session.commit()
    return jsonify({"ok": True, "hint": hint, "hints_used": state["hints_used"]})

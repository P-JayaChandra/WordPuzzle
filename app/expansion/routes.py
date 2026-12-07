"""JSON endpoints for local validation and reproducible daily challenges."""
from __future__ import annotations

from datetime import date
from flask import jsonify, request

from app.expansion import expansion_bp
from app.content.puzzle_validation import (
    validate_anagram, validate_multiple_choice, validate_word_search,
)
from app.games.daily_seed import daily_challenge_key, daily_seed


VALIDATORS = {
    "anagram": validate_anagram,
    "word_search": validate_word_search,
    "multiple_choice": validate_multiple_choice,
}


@expansion_bp.post("/puzzles/validate/<kind>")
def validate_puzzle(kind: str):
    """Validate a puzzle draft without saving or publishing it."""
    validator = VALIDATORS.get(kind)
    if validator is None:
        return jsonify({"error": "unsupported puzzle kind"}), 404
    payload = request.get_json(silent=True)
    if payload is None:
        return jsonify({"error": "request body must be valid JSON"}), 400
    report = validator(payload)
    return jsonify({
        "valid": report.valid,
        "errors": [issue.__dict__ for issue in report.errors],
        "warnings": [issue.__dict__ for issue in report.warnings],
    }), 200 if report.valid else 422


@expansion_bp.get("/daily/<slug>")
def get_daily_challenge_key(slug: str):
    """Return the stable offline seed for a game and calendar date."""
    raw_date = request.args.get("date")
    try:
        challenge_date = date.fromisoformat(raw_date) if raw_date else date.today()
    except ValueError:
        return jsonify({"error": "date must use YYYY-MM-DD"}), 400
    if not slug or len(slug) > 40 or not slug.replace("_", "").isalnum():
        return jsonify({"error": "invalid game slug"}), 400
    return jsonify({
        "game": slug,
        "date": challenge_date.isoformat(),
        "seed": daily_seed(slug, challenge_date),
        "key": daily_challenge_key(slug, challenge_date),
    })


@expansion_bp.get("/health")
def expansion_health():
    """Simple readiness response for the expansion endpoints."""
    return jsonify({"status": "ok", "api_version": 2, "offline_capable": True})

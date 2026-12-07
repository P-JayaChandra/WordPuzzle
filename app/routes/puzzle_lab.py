"""Puzzle Lab routes for offline word analysis and daily challenge discovery."""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from flask import Blueprint, current_app, jsonify, render_template, request
from flask_login import login_required

from app.puzzle_lab import (
    AnagramIndex,
    DailyPackFactory,
    WordLadderSolver,
    profile_word,
    rack_matches,
    words_with_pattern,
)

puzzle_lab_bp = Blueprint("puzzle_lab", __name__, url_prefix="/puzzle-lab")


@lru_cache(maxsize=1)
def _offline_words(data_path: str) -> tuple[str, ...]:
    """Load the bundled word corpus once per worker; no network access is used."""
    path = Path(data_path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    words = payload.get("words", [])
    return tuple(sorted({str(item.get("word", "")).strip().upper()
                         for item in words if isinstance(item, dict)
                         and str(item.get("word", "")).isalpha()}))


def _words() -> tuple[str, ...]:
    path = Path(current_app.config["DATA_DIR"]) / "words_master.json"
    return _offline_words(str(path.resolve()))


@puzzle_lab_bp.get("/")
@login_required
def index():
    """Render the offline puzzle laboratory and its available tools."""
    return render_template("puzzle_lab/index.html", dictionary_count=len(_words()))


@puzzle_lab_bp.get("/api/ladder")
@login_required
def api_ladder():
    """Return a shortest word-ladder path for two valid corpus words."""
    start = (request.args.get("start") or "").strip().upper()
    goal = (request.args.get("goal") or "").strip().upper()
    if not start.isalpha() or not goal.isalpha() or not 2 <= len(start) <= 12 or len(start) != len(goal):
        return jsonify({"ok": False, "error": "Enter two words of equal length (2–12 letters)."}), 400
    path = WordLadderSolver(_words()).shortest_path(start, goal)
    if path is None:
        return jsonify({"ok": False, "error": "No transformation path was found in the offline dictionary."}), 404
    return jsonify({"ok": True, "path": path, "moves": len(path) - 1})


@puzzle_lab_bp.get("/api/analyze")
@login_required
def api_analyze():
    """Return a lexical profile and anagram family for a dictionary word."""
    word = (request.args.get("word") or "").strip().upper()
    if not word.isalpha() or not 2 <= len(word) <= 20:
        return jsonify({"ok": False, "error": "Enter a word containing 2–20 letters."}), 400
    vocabulary = _words()
    if word not in vocabulary:
        return jsonify({"ok": False, "error": "That word is not in the offline dictionary."}), 404
    profile = profile_word(word)
    anagrams = AnagramIndex(vocabulary).find(word)
    return jsonify({"ok": True, "profile": {
        "word": profile.word, "length": profile.length,
        "unique_letters": profile.unique_letters,
        "vowels": profile.vowel_count, "consonants": profile.consonant_count,
        "repeated_letters": dict(profile.repeated_letters),
        "palindrome": profile.palindrome,
    }, "anagrams": list(anagrams)})


@puzzle_lab_bp.get("/api/rack")
@login_required
def api_rack():
    """Find dictionary words constructible from a finite letter rack."""
    rack = (request.args.get("letters") or "").strip().upper()
    if not rack.isalpha() or not 2 <= len(rack) <= 15:
        return jsonify({"ok": False, "error": "Enter a rack containing 2–15 letters."}), 400
    matches = rack_matches(_words(), rack)
    return jsonify({"ok": True, "rack": rack, "count": len(matches), "words": matches[:100]})


@puzzle_lab_bp.get("/api/daily")
@login_required
def api_daily():
    """Return today's deterministic challenge pack without revealing solutions."""
    try:
        pack = DailyPackFactory.create(_words())
    except ValueError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 503
    return jsonify({"ok": True, "pack": pack.to_dict()})

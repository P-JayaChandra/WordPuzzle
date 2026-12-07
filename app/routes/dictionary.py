"""Offline Dictionary Explorer, Pattern Matcher, Fuzzy Search, and Wordle Opener Analyzer."""

from __future__ import annotations

from flask import Blueprint, current_app, render_template, request
import json
from pathlib import Path

from app.models import Word, WordCategory
from app.utils.validators import VALID_DIFFICULTIES, clamp_int
from app.word_engine import OfflineLexicon
from app.word_engine.linguistics import (
    WordTrie,
    fuzzy_suggest,
    rank_wordle_openers,
    soundex,
)

dictionary_bp = Blueprint("dictionary", __name__, url_prefix="/dictionary")


@dictionary_bp.route("/")
def index():
    """Search, filter, pattern-match, and analyze offline words."""
    query_str = (request.args.get("q") or "").strip().upper()
    pattern = (request.args.get("pattern") or "").strip().upper()
    diff = (request.args.get("difficulty") or "").strip().lower()
    cat_slug = (request.args.get("category") or "").strip().lower()
    page = clamp_int(request.args.get("page"), 1, 500, 1)

    categories = WordCategory.query.filter_by(is_active=True).order_by(WordCategory.name.asc()).all()
    q = Word.query.filter(Word.is_active.is_(True))

    if diff in VALID_DIFFICULTIES:
        q = q.filter(Word.difficulty == diff)
    if cat_slug:
        cat = WordCategory.query.filter_by(slug=cat_slug).first()
        if cat:
            q = q.filter(Word.category_id == cat.id)
    if query_str:
        q = q.filter(Word.text.ilike(f"%{query_str}%"))

    pagination = q.order_by(Word.text.asc()).paginate(page=page, per_page=24, error_out=False)

    all_active_words = [row[0] for row in Word.query.with_entities(Word.text).filter_by(is_active=True).all()]
    pattern_matches: list[str] = []
    fuzzy_matches: list[tuple[str, int]] = []
    phonetic_matches: list[str] = []

    if pattern and "?" in pattern:
        trie = WordTrie(all_active_words)
        pattern_matches = trie.match_pattern(pattern, limit=24)
    elif query_str and len(pagination.items) == 0:
        fuzzy_matches = fuzzy_suggest(query_str, all_active_words, max_distance=2, limit=10)

    if query_str and query_str.isalpha():
        code = soundex(query_str)
        phonetic_matches = [w for w in all_active_words if soundex(w) == code and w != query_str][:10]

    word_details = []
    for w in pagination.items:
        word_details.append(
            {
                "word": w,
                "synonyms": OfflineLexicon.parse_list(w.synonyms_json),
                "antonyms": OfflineLexicon.parse_list(w.antonyms_json),
                "soundex": soundex(w.text),
            }
        )

    return render_template(
        "dictionary/index.html",
        word_details=word_details,
        pagination=pagination,
        categories=categories,
        difficulties=VALID_DIFFICULTIES,
        query_str=query_str,
        pattern=pattern,
        diff=diff,
        cat_slug=cat_slug,
        pattern_matches=pattern_matches,
        fuzzy_matches=fuzzy_matches,
        phonetic_matches=phonetic_matches,
    )


@dictionary_bp.route("/analyzer")
def wordle_analyzer():
    """Display top mathematically ranked 5-letter Wordle opening words."""
    five_letters = [
        row[0]
        for row in Word.query.with_entities(Word.text)
        .filter(Word.is_active.is_(True), Word.length == 5)
        .all()
    ]
    top_openers = rank_wordle_openers(five_letters, top_n=20)
    return render_template(
        "dictionary/analyzer.html",
        openers=top_openers,
        total_five_letter=len(five_letters),
    )


@dictionary_bp.route("/roots")
def etymology_roots():
    """Browse curated Greek and Latin word roots offline."""
    roots_path = Path(current_app.config["DATA_DIR"]) / "etymology_roots.json"
    roots = json.loads(roots_path.read_text(encoding="utf-8")) if roots_path.exists() else []
    origin = (request.args.get("origin") or "").strip().lower()
    if origin in {"greek", "latin"}:
        roots = [r for r in roots if r.get("origin", "").lower() == origin]
    return render_template("dictionary/roots.html", roots=roots, origin=origin)

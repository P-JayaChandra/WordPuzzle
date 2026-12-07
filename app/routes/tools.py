"""Offline Morphological & Word Analysis Workbench routes."""

from __future__ import annotations

from flask import Blueprint, render_template, request

from app.models import Word
from app.utils.validators import sanitize_word
from app.word_engine.morphology import MorphologyAnalyzer

tools_bp = Blueprint("tools", __name__, url_prefix="/tools")


@tools_bp.route("/morphology")
def morphology():
    """Inspect word structure, Scrabble tile points, rhymes, and corpus letter frequency."""
    raw = request.args.get("word", "WORDVERSE")
    cleaned = sanitize_word(raw) or "WORDVERSE"
    analysis = MorphologyAnalyzer.analyze_word(cleaned)

    lexicon_words = [
        row[0] for row in Word.query.with_entities(Word.text).filter_by(is_active=True).all()
    ]
    rhymes = MorphologyAnalyzer.find_suffix_rhymes(cleaned, lexicon_words, limit=16)
    freq = MorphologyAnalyzer.letter_frequency(lexicon_words)

    return render_template(
        "tools/morphology.html",
        analysis=analysis,
        rhymes=rhymes,
        freq_labels=[pair[0] for pair in freq],
        freq_values=[pair[1] for pair in freq],
    )

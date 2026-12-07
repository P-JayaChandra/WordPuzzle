"""Spaced-Repetition Vocabulary Flashcard Studio routes."""

from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.models import StudyCard
from app.services.study_service import StudyService
from app.utils.validators import VALID_DIFFICULTIES, clamp_int
from app.word_engine import OfflineLexicon

study_bp = Blueprint("study", __name__, url_prefix="/study")


@study_bp.route("/")
@login_required
def index():
    """Display due SM-2 flashcards and deck progress."""
    summary = StudyService.get_deck_summary(current_user.id)
    next_card = summary["due_cards"][0] if summary["due_cards"] else None
    next_synonyms = (
        OfflineLexicon.parse_list(next_card.word.synonyms_json) if next_card else []
    )
    next_antonyms = (
        OfflineLexicon.parse_list(next_card.word.antonyms_json) if next_card else []
    )
    return render_template(
        "study/index.html",
        summary=summary,
        next_card=next_card,
        next_synonyms=next_synonyms,
        next_antonyms=next_antonyms,
        difficulties=VALID_DIFFICULTIES,
    )


@study_bp.route("/enroll", methods=["POST"])
@login_required
def enroll():
    """Enroll a batch of words or a single word into the user's SM-2 deck."""
    word_id = request.form.get("word_id")
    if word_id:
        wid = clamp_int(word_id, 1, 10_000_000, 0)
        card = StudyService.add_single_word(current_user.id, wid)
        flash(
            f"Added '{card.word.text}' to your study deck." if card else "Word not found.",
            "success" if card else "warning",
        )
        return redirect(request.referrer or url_for("study.index"))

    difficulty = (request.form.get("difficulty") or "").strip().lower()
    added = StudyService.enroll_words(current_user.id, difficulty=difficulty or None, limit=10)
    flash(f"Added {added} new flashcards to your study deck.", "success" if added else "info")
    return redirect(url_for("study.index"))


@study_bp.route("/review/<int:card_id>", methods=["POST"])
@login_required
def review(card_id: int):
    """Submit SM-2 confidence rating (0..5) for a due card."""
    card = StudyCard.query.filter_by(id=card_id, user_id=current_user.id).first()
    if card is None:
        flash("Flashcard not found.", "warning")
        return redirect(url_for("study.index"))

    quality = clamp_int(request.form.get("quality"), 0, 5, 3)
    StudyService.apply_sm2_review(card, quality)
    flash(
        f"Reviewed {card.word.text}: next review in {card.interval_days} day(s).",
        "success",
    )
    return redirect(url_for("study.index"))

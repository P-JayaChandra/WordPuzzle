"""Offline lexicon loader and SQLite synchronization engine."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.extensions import db
from app.models import Word, WordCategory
from app.utils.validators import is_valid_word_token, sanitize_word


DEFAULT_CATEGORIES: tuple[dict[str, str], ...] = (
    {"slug": "everyday", "name": "Everyday Life", "description": "Common words used in daily conversation and writing.", "icon": "bi-chat-quote"},
    {"slug": "science", "name": "Science & Cosmos", "description": "Physics, biology, chemistry, astronomy, and scientific method.", "icon": "bi-atom"},
    {"slug": "nature", "name": "Nature & Earth", "description": "Landscapes, weather, flora, fauna, and ecosystems.", "icon": "bi-tree"},
    {"slug": "technology", "name": "Technology & Computing", "description": "Software, engineering, logic, and digital systems.", "icon": "bi-cpu"},
    {"slug": "literature", "name": "Literature & Rhetoric", "description": "Storytelling, poetry, grammar, and expressive vocabulary.", "icon": "bi-book"},
    {"slug": "arts", "name": "Arts & Music", "description": "Visual arts, rhythm, harmony, design, and theatre.", "icon": "bi-palette"},
    {"slug": "adventure", "name": "Adventure & Strategy", "description": "Exploration, quests, navigation, and tactical play.", "icon": "bi-compass"},
    {"slug": "mind", "name": "Mind & Wisdom", "description": "Cognition, philosophy, memory, and virtue.", "icon": "bi-lightbulb"},
)


class OfflineLexicon:
    """In-process and SQLite-backed offline dictionary query interface."""

    def __init__(self, data_path: Path | None = None) -> None:
        self.data_path = data_path

    def load_json_entries(self) -> list[dict[str, Any]]:
        """Read curated offline word records from words_master.json."""
        if not self.data_path or not self.data_path.exists():
            return []
        payload = json.loads(self.data_path.read_text(encoding="utf-8"))
        if isinstance(payload, dict):
            return list(payload.get("words", []))
        if isinstance(payload, list):
            return payload
        return []

    def sync_to_database(self) -> dict[str, int]:
        """Ensure categories and offline words from JSON exist in SQLite."""
        cat_map: dict[str, WordCategory] = {}
        categories_created = 0
        for item in DEFAULT_CATEGORIES:
            cat = WordCategory.query.filter_by(slug=item["slug"]).first()
            if cat is None:
                cat = WordCategory(
                    slug=item["slug"],
                    name=item["name"],
                    description=item["description"],
                    icon=item["icon"],
                    is_active=True,
                )
                db.session.add(cat)
                categories_created += 1
            cat_map[item["slug"]] = cat
        db.session.flush()

        words_created = 0
        existing_texts = {
            row[0] for row in db.session.query(Word.text).all()
        }

        for entry in self.load_json_entries():
            raw_text = sanitize_word(str(entry.get("word", "")))
            if not is_valid_word_token(raw_text, min_len=3, max_len=24):
                continue
            if raw_text in existing_texts:
                continue

            cat_slug = str(entry.get("category", "everyday")).strip().lower()
            category = cat_map.get(cat_slug) or cat_map["everyday"]
            difficulty = str(entry.get("difficulty", "intermediate")).strip().lower()
            if difficulty not in {"beginner", "intermediate", "advanced", "expert"}:
                difficulty = "intermediate"

            synonyms = [
                sanitize_word(s).lower()
                for s in entry.get("synonyms", [])
                if sanitize_word(s)
            ]
            antonyms = [
                sanitize_word(a).lower()
                for a in entry.get("antonyms", [])
                if sanitize_word(a)
            ]

            word = Word(
                text=raw_text,
                length=len(raw_text),
                difficulty=difficulty,
                category_id=category.id,
                meaning=str(entry.get("meaning", "")).strip() or f"A {difficulty} English word.",
                example_sentence=str(entry.get("example", "")).strip(),
                synonyms_json=json.dumps(synonyms[:6]),
                antonyms_json=json.dumps(antonyms[:6]),
                part_of_speech=str(entry.get("pos", "noun")).strip().lower()[:24],
                phonetic_hint=str(entry.get("phonetic", "")).strip()[:80],
                frequency_score=int(entry.get("frequency", 50)),
                is_active=True,
                is_wordle_target=bool(entry.get("wordle_target", len(raw_text) == 5)),
            )
            db.session.add(word)
            existing_texts.add(raw_text)
            words_created += 1

        db.session.commit()
        return {"categories_created": categories_created, "words_created": words_created}

    @staticmethod
    def parse_list(raw_json: str | None) -> list[str]:
        """Safely decode synonyms/antonyms JSON array."""
        if not raw_json:
            return []
        try:
            data = json.loads(raw_json)
            return [str(x) for x in data] if isinstance(data, list) else []
        except (json.JSONDecodeError, TypeError):
            return []

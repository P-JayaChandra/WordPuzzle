"""Vocabulary Quiz engine: Synonyms, Antonyms, Word Meanings, and Missing Letters MCQs."""

from __future__ import annotations

import random
from typing import Any

from app.games.base import BaseGameEngine, DIFFICULTY_SCORE_MULT, GameMetadata
from app.word_engine import OfflineLexicon, WordGenerator

QUIZ_CONFIG: dict[str, tuple[int, int]] = {
    # difficulty -> (question_count, time_limit)
    "beginner": (6, 180),
    "intermediate": (8, 180),
    "advanced": (10, 160),
    "expert": (12, 150),
}


class VocabularyQuizEngine(BaseGameEngine):
    """Generates mixed offline Vocabulary Quiz MCQs across 4 question types."""

    metadata = GameMetadata(
        slug="vocab_quiz",
        name="Vocabulary Quiz",
        tagline="Test synonyms, antonyms, definitions, and missing letters.",
        description="Challenge your command of English across four rotating MCQ formats powered entirely by our offline lexicon.",
        instructions=(
            "Answer each multiple-choice question by picking the matching synonym, antonym, "
            "word meaning, or missing-letter completion."
        ),
        icon="bi-mortarboard-fill",
        accent_color="#a855f7",
        base_xp=60,
        sort_order=8,
    )

    QUESTION_TYPES = ("meaning", "synonym", "antonym", "missing_letters")

    @classmethod
    def _build_question(cls, word_obj, q_type: str, rng: random.Random) -> dict[str, Any]:
        syns = OfflineLexicon.parse_list(word_obj.synonyms_json)
        ants = OfflineLexicon.parse_list(word_obj.antonyms_json)

        if q_type == "synonym" and syns:
            correct_answer = syns[0].title()
            distractors = WordGenerator.build_vocab_distractors(word_obj, field="synonym", count=3, rng=rng)
            prompt = f"Which word is a closest SYNONYM of \"{word_obj.text.title()}\"?"
            badge = "Synonym"
        elif q_type == "antonym" and ants:
            correct_answer = ants[0].title()
            distractors = WordGenerator.build_vocab_distractors(word_obj, field="antonym", count=3, rng=rng)
            prompt = f"Which word is an ANTONYM (opposite) of \"{word_obj.text.title()}\"?"
            badge = "Antonym"
        elif q_type == "missing_letters" and len(word_obj.text) >= 4:
            chars = list(word_obj.text)
            hide_idx = rng.randint(1, len(chars) - 2)
            missing_ch = chars[hide_idx]
            chars[hide_idx] = "_"
            masked = " ".join(chars)
            correct_answer = missing_ch
            vowel_set = ["A", "E", "I", "O", "U"]
            cons_set = ["R", "S", "T", "L", "N", "M", "P", "C", "D"]
            pool = vowel_set if missing_ch in vowel_set else cons_set
            distractors = [ch for ch in pool if ch != missing_ch]
            rng.shuffle(distractors)
            distractors = distractors[:3]
            prompt = f"Complete the missing letter for \"{masked}\" ({word_obj.meaning})"
            badge = "Missing Letter"
        else:
            correct_answer = word_obj.meaning
            distractors = WordGenerator.build_vocab_distractors(word_obj, field="meaning", count=3, rng=rng)
            prompt = f"What is the meaning of \"{word_obj.text.title()}\" ({word_obj.part_of_speech})?"
            badge = "Word Meaning"

        options = [correct_answer] + distractors[:3]
        while len(options) < 4:
            filler = f"Option {len(options) + 1}"
            if filler not in options:
                options.append(filler)
        rng.shuffle(options)

        return {
            "word": word_obj.text,
            "q_type": badge,
            "prompt": prompt,
            "options": options,
            "correct_answer": correct_answer,
            "eliminated": [],
            "selected": None,
            "is_correct": None,
            "meaning": word_obj.meaning,
        }

    def create_initial_state(
        self,
        difficulty: str,
        mode: str,
        exclude_words: set[str],
        seed_words: list[str] | None = None,
        rng: random.Random | None = None,
    ) -> tuple[dict[str, Any], list[str], int]:
        chooser = rng or self.build_rng(mode, self.metadata.slug)
        q_count, time_limit = QUIZ_CONFIG.get(difficulty, (8, 180))

        picked = WordGenerator.pick_words(
            count=q_count,
            difficulty=difficulty,
            min_length=4,
            max_length=11,
            exclude_words=exclude_words,
            require_synonyms=True,
            require_antonyms=True,
            rng=chooser,
        )
        questions = []
        used = []
        for idx, w in enumerate(picked):
            q_type = self.QUESTION_TYPES[idx % len(self.QUESTION_TYPES)]
            questions.append(self._build_question(w, q_type, chooser))
            used.append(w.text)

        state: dict[str, Any] = {
            "questions": questions,
            "current_index": 0,
            "total_questions": len(questions),
            "correct_count": 0,
            "hints_used": 0,
            "finished": False,
            "won": False,
            "score": 0,
            "accuracy": 0.0,
        }
        return state, used, time_limit

    def public_state(self, state: dict[str, Any], reveal_solution: bool = False) -> dict[str, Any]:
        idx = min(state["current_index"], max(0, len(state["questions"]) - 1))
        q = state["questions"][idx] if state["questions"] else {}
        return {
            "current_index": idx + 1,
            "total_questions": state["total_questions"],
            "correct_count": state["correct_count"],
            "q_type": q.get("q_type", ""),
            "prompt": q.get("prompt", ""),
            "options": q.get("options", []),
            "eliminated": q.get("eliminated", []),
            "hints_used": state["hints_used"],
            "finished": state["finished"],
            "won": state["won"],
            "score": state["score"],
            "accuracy": state["accuracy"],
            "review": [
                {
                    "word": item["word"],
                    "q_type": item["q_type"],
                    "correct_answer": item["correct_answer"],
                    "selected": item["selected"],
                    "is_correct": item["is_correct"],
                }
                for item in state["questions"]
            ]
            if (state["finished"] or reveal_solution)
            else None,
        }

    def process_action(
        self,
        state: dict[str, Any],
        action: str,
        payload: dict[str, Any],
        difficulty: str,
        elapsed_seconds: int = 0,
    ) -> dict[str, Any]:
        if state.get("finished"):
            return {"ok": False, "error": "Vocabulary Quiz is already complete."}

        idx = state["current_index"]
        q = state["questions"][idx]

        if action == "hint":
            wrong = [o for o in q["options"] if o != q["correct_answer"] and o not in q["eliminated"]]
            if len(wrong) < 2:
                return {"ok": False, "error": "50/50 hint already used on this question."}
            q["eliminated"].extend(wrong[:2])
            state["hints_used"] += 1
            return {
                "ok": True,
                "eliminated": q["eliminated"],
                "message": "50/50 Hint: Removed two incorrect choices.",
                "finished": False,
                "won": False,
            }

        if action != "answer":
            return {"ok": False, "error": "Unsupported action."}

        choice = str(payload.get("choice", ""))
        if choice not in q["options"]:
            return {"ok": False, "error": "Please select one of the available choices."}

        is_correct = choice == q["correct_answer"]
        q["selected"] = choice
        q["is_correct"] = is_correct

        mult = DIFFICULTY_SCORE_MULT.get(difficulty, 1.0)
        if is_correct:
            state["correct_count"] += 1
            state["score"] += int(round(80 * mult))

        if state["current_index"] + 1 < state["total_questions"]:
            state["current_index"] += 1
            return {
                "ok": True,
                "was_correct": is_correct,
                "correct_answer": q["correct_answer"],
                "finished": False,
                "won": False,
                "score": state["score"],
                "message": "Correct!" if is_correct else f"Answer: {q['correct_answer']}",
            }

        state["finished"] = True
        total = max(1, state["total_questions"])
        acc = round((state["correct_count"] / total) * 100.0, 1)
        state["accuracy"] = acc
        won = acc >= 60.0
        state["won"] = won
        if won:
            time_bonus = max(0, 90 - elapsed_seconds // 3)
            hint_penalty = state["hints_used"] * 20
            state["score"] = max(60, state["score"] + time_bonus - hint_penalty)
        return {
            "ok": True,
            "was_correct": is_correct,
            "correct_answer": q["correct_answer"],
            "finished": True,
            "won": won,
            "score": state["score"],
            "accuracy": acc,
            "message": f"Quiz complete: {state['correct_count']}/{total} ({acc}%)!",
        }

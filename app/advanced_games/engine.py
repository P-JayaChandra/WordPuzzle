"""Deterministic, offline puzzle generators and answer evaluators.

All public puzzle payloads omit their answer key. The private answer is stored
separately in a compact state dictionary by the Flask route.
"""
from __future__ import annotations

from dataclasses import dataclass
import random
import re
from typing import Any, Iterable

WORD_BANK: dict[str, list[str]] = {
    "nature": ["forest", "river", "planet", "flower", "meadow", "ocean", "thunder", "valley"],
    "science": ["atom", "energy", "gravity", "neutron", "oxygen", "molecule", "quantum", "fusion"],
    "everyday": ["window", "garden", "pencil", "basket", "coffee", "button", "pocket", "orange"],
    "technology": ["python", "browser", "binary", "server", "memory", "kernel", "syntax", "module"],
    "arts": ["canvas", "melody", "rhythm", "poetry", "sculpture", "theatre", "palette", "sonnet"],
}
DEFINITIONS: tuple[dict[str, Any], ...] = (
    {"word": "orbit", "clue": "The curved path followed by an object around another body.", "choices": ["orbit", "habitat", "horizon", "climate"], "category": "science"},
    {"word": "melody", "clue": "A sequence of musical notes perceived as a tune.", "choices": ["rhythm", "melody", "tempo", "harmony"], "category": "arts"},
    {"word": "syntax", "clue": "The rules that govern how symbols or words are arranged.", "choices": ["syntax", "texture", "context", "volume"], "category": "technology"},
    {"word": "meadow", "clue": "A field of grass and wild flowers.", "choices": ["desert", "meadow", "glacier", "harbor"], "category": "nature"},
    {"word": "pocket", "clue": "A small sewn pouch in clothing for carrying items.", "choices": ["basket", "pocket", "drawer", "wallet"], "category": "everyday"},
    {"word": "gravity", "clue": "The force that attracts objects with mass toward one another.", "choices": ["friction", "gravity", "pressure", "magnetism"], "category": "science"},
    {"word": "palette", "clue": "A range of colors used by an artist.", "choices": ["palette", "stencil", "easel", "frame"], "category": "arts"},
    {"word": "browser", "clue": "Software used to access and view websites.", "choices": ["compiler", "browser", "router", "kernel"], "category": "technology"},
)
ODD_GROUPS: tuple[dict[str, Any], ...] = (
    {"words": ["oak", "maple", "birch", "tulip"], "odd": "tulip", "reason": "Tulip is a flower; the others are trees."},
    {"words": ["triangle", "square", "circle", "carrot"], "odd": "carrot", "reason": "Carrot is a vegetable; the others are geometric shapes."},
    {"words": ["copper", "silver", "gold", "cotton"], "odd": "cotton", "reason": "Cotton is a plant fibre; the others are metals."},
    {"words": ["violin", "flute", "trumpet", "helmet"], "odd": "helmet", "reason": "A helmet is protective equipment; the others are musical instruments."},
    {"words": ["mercury", "venus", "mars", "sirius"], "odd": "sirius", "reason": "Sirius is a star; the others are planets."},
    {"words": ["kilogram", "metre", "second", "lantern"], "odd": "lantern", "reason": "Lantern is an object; the others are measurement units."},
)
VOWELS = "aeiou"
DIFFICULTY_MULTIPLIER = {"beginner": 1.0, "intermediate": 1.25, "advanced": 1.6, "expert": 2.0}
GAME_CATALOG = {
    "missing_vowels": {"name": "Vowel Rescue", "description": "Restore the missing vowels to reveal the word.", "icon": "bi-fonts"},
    "odd_one_out": {"name": "Odd One Out", "description": "Find the word that does not belong in the group.", "icon": "bi-puzzle"},
    "definition_detective": {"name": "Definition Detective", "description": "Match a concise definition to the correct word.", "icon": "bi-search"},
    "word_chain": {"name": "Word Chain", "description": "Keep the chain alive by entering a word that starts with the last letter.", "icon": "bi-link-45deg"},
    "word_morph": {"name": "Word Morph", "description": "Change one letter at a time to reach the target word.", "icon": "bi-arrow-left-right"},
}
DIFFICULTIES = tuple(DIFFICULTY_MULTIPLIER)


class ArcadeError(ValueError):
    """Raised when an arcade request contains an invalid game action."""


def _clean_answer(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    return re.sub(r"[^a-z]", "", value.strip().lower())


def _bank_words() -> list[str]:
    return sorted({word.lower() for words in WORD_BANK.values() for word in words})


def _pick(rng: random.Random, items: Iterable[Any]) -> Any:
    values = list(items)
    if not values:
        raise ArcadeError("No puzzle content is available.")
    return rng.choice(values)


def create_round(game: str, difficulty: str = "intermediate", seed: int | None = None) -> dict[str, Any]:
    """Create one puzzle. `answer` is private and must never be sent to a client."""
    game = (game or "").strip().lower()
    difficulty = (difficulty or "intermediate").strip().lower()
    if game not in GAME_CATALOG:
        raise ArcadeError("Unknown arcade game.")
    if difficulty not in DIFFICULTIES:
        raise ArcadeError("Unknown difficulty.")
    rng = random.Random(seed)
    if game == "missing_vowels":
        words = [w for w in _bank_words() if len(w) >= (5 if difficulty in {"advanced", "expert"} else 4)]
        answer = _pick(rng, words)
        mask = "".join("_" if ch in VOWELS else ch for ch in answer)
        if difficulty == "expert":
            mask = "".join("_" if ch in VOWELS or (i % 3 == 1 and ch not in VOWELS) else ch for i, ch in enumerate(answer))
        return {"game": game, "prompt": mask, "display": mask.upper(), "length": len(answer), "category": _category_for(answer), "answer": answer, "hint": f"The word has {len(answer)} letters."}
    if game == "odd_one_out":
        group = dict(_pick(rng, ODD_GROUPS))
        words = list(group["words"])
        rng.shuffle(words)
        return {"game": game, "prompt": "Choose the item that does not belong.", "words": words, "answer": group["odd"], "explanation": group["reason"], "hint": "Think about the shared category of most items."}
    if game == "definition_detective":
        item = dict(_pick(rng, DEFINITIONS))
        choices = list(item["choices"])
        rng.shuffle(choices)
        return {"game": game, "prompt": item["clue"], "choices": choices, "category": item["category"], "answer": item["word"], "hint": f"The answer belongs to the {item['category']} category."}
    if game == "word_chain":
        words = [w for w in _bank_words() if len(w) >= (5 if difficulty in {"advanced", "expert"} else 3)]
        eligible_starts = [
            word for word in words
            if any(candidate != word and candidate[0] == word[-1] for candidate in words)
        ]
        start = _pick(rng, eligible_starts)
        candidates = [word for word in words if word != start and word[0] == start[-1]]
        next_word = _pick(rng, candidates)
        return {"game": game, "prompt": f"Enter a word beginning with '{start[-1].upper()}'.", "start_word": start, "required_letter": start[-1], "answer": next_word, "hint": f"Try a {len(next_word)}-letter word from the offline word bank."}
    if game == "word_morph":
        pairs = [
            ("cold", "cord", ["cold", "cord"]),
            ("warm", "ward", ["warm", "ward"]),
            ("game", "gate", ["game", "gate"]),
            ("care", "case", ["care", "case"]),
            ("lead", "load", ["lead", "load"]),
            ("hand", "hard", ["hand", "hard"]),
        ]
        start, target, path = _pick(rng, pairs)
        if difficulty in {"advanced", "expert"}:
            pairs = [("cold", "warm", ["cold", "cord", "card", "ward", "warm"]),
                     ("game", "hard", ["game", "gape", "tape", "tare", "care", "card", "hard"])]
            start, target, path = _pick(rng, pairs)
        return {"game": game, "prompt": "Change one letter at a time. Every step must be a valid word.", "start_word": start, "target_word": target, "max_steps": max(2, len(path) + (1 if difficulty == "expert" else 0)), "answer": path, "hint": f"Reach {target.upper()} by changing one letter per step."}
    raise ArcadeError("This game is not implemented.")


def _category_for(word: str) -> str:
    for category, words in WORD_BANK.items():
        if word in words:
            return category
    return "general"


def evaluate_answer(puzzle: dict[str, Any], response: Any) -> dict[str, Any]:
    """Validate an answer and return normalized feedback without leaking hidden data."""
    game = puzzle.get("game")
    correct = False
    normalized: Any = None
    if game in {"missing_vowels", "definition_detective", "odd_one_out"}:
        normalized = _clean_answer(response)
        correct = normalized == _clean_answer(puzzle.get("answer"))
    elif game == "word_chain":
        normalized = _clean_answer(response)
        known_words = set(_bank_words())
        correct = (
            bool(normalized)
            and normalized in known_words
            and normalized[0] == puzzle.get("required_letter")
            and normalized != puzzle.get("start_word")
        )
    elif game == "word_morph":
        if isinstance(response, list):
            normalized = [_clean_answer(item) for item in response if isinstance(item, str)]
        elif isinstance(response, str):
            normalized = [_clean_answer(item) for item in response.split(",")]
        else:
            normalized = []
        expected = puzzle.get("answer", [])
        correct = normalized == expected and _valid_morph_path(normalized)
    return {"correct": bool(correct), "normalized": normalized, "feedback": "Correct!" if correct else "Not quite. Try again."}


def _valid_morph_path(path: list[str]) -> bool:
    if len(path) < 2:
        return False
    return all(len(a) == len(b) and sum(x != y for x, y in zip(a, b)) == 1 for a, b in zip(path, path[1:]))


def make_hint(puzzle: dict[str, Any], hint_level: int = 1) -> str:
    """Return progressively more useful hints without exposing the complete answer."""
    level = max(1, min(int(hint_level), 3))
    game = puzzle.get("game")
    if level == 1:
        return str(puzzle.get("hint", "Look carefully at the puzzle."))
    answer = puzzle.get("answer")
    if game == "missing_vowels":
        return f"It starts with '{str(answer)[0].upper()}' and has {len(str(answer))} letters."
    if game == "definition_detective":
        return f"The answer starts with '{str(answer)[0].upper()}' and is in {puzzle.get('category', 'general')}."
    if game == "odd_one_out":
        return "Look for the item that belongs to a different type or group."
    if game == "word_chain":
        return f"The answer starts with '{puzzle.get('required_letter', '').upper()}'."
    if game == "word_morph":
        path = answer if isinstance(answer, list) else []
        return f"The first step changes '{path[0].upper()}' toward '{path[-1].upper()}'."
    return "Try a different approach."


def score_round(correct: bool, elapsed_seconds: int, difficulty: str, hints_used: int = 0, streak: int = 0) -> int:
    """Calculate a transparent integer score with bounded time and hint penalties."""
    if not correct:
        return 0
    if difficulty not in DIFFICULTY_MULTIPLIER:
        raise ArcadeError("Unknown difficulty.")
    elapsed = max(0, min(int(elapsed_seconds), 3600))
    hints = max(0, min(int(hints_used), 10))
    chain = max(0, min(int(streak), 20))
    base = max(25, 100 - elapsed // 2)
    hint_penalty = min(60, hints * 20)
    streak_bonus = min(50, chain * 5)
    return max(5, int((base - hint_penalty + streak_bonus) * DIFFICULTY_MULTIPLIER[difficulty]))


@dataclass
class ArcadeEngine:
    """Small stateful facade used by routes and command-line tests."""

    game: str
    difficulty: str = "intermediate"
    seed: int | None = None

    def new_round(self) -> dict[str, Any]:
        self.puzzle = create_round(self.game, self.difficulty, self.seed)
        self.hints_used = 0
        self.streak = 0
        self.started_at = 0
        return self.public_puzzle()

    def public_puzzle(self) -> dict[str, Any]:
        if not hasattr(self, "puzzle"):
            raise ArcadeError("Start a round first.")
        return {key: value for key, value in self.puzzle.items() if key not in {"answer", "explanation"}}

    def answer(self, response: Any, elapsed_seconds: int = 0) -> dict[str, Any]:
        if not hasattr(self, "puzzle"):
            raise ArcadeError("Start a round first.")
        result = evaluate_answer(self.puzzle, response)
        if result["correct"]:
            self.streak += 1
        else:
            self.streak = 0
        result["score"] = score_round(result["correct"], elapsed_seconds, self.difficulty, self.hints_used, self.streak)
        if result["correct"] and self.puzzle.get("explanation"):
            result["explanation"] = self.puzzle["explanation"]
        return result

    def hint(self) -> str:
        if not hasattr(self, "puzzle"):
            raise ArcadeError("Start a round first.")
        self.hints_used += 1
        return make_hint(self.puzzle, self.hints_used)

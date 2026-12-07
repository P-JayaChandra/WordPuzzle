"""Reusable puzzle payload validation with field-level diagnostics."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Mapping, Sequence
import re

@dataclass(frozen=True)
class ValidationIssue:
    field: str
    code: str
    message: str

@dataclass(frozen=True)
class ValidationResult:
    valid: bool
    issues: tuple[ValidationIssue, ...]
    normalized: Mapping[str, Any]

    def errors_for(self, field: str) -> list[ValidationIssue]:
        return [issue for issue in self.issues if issue.field == field]

class PuzzlePayloadValidator:
    def __init__(self, max_text: int = 500, max_options: int = 12) -> None:
        self.max_text = max_text
        self.max_options = max_options

    def validate_multiple_choice(self, payload: Mapping[str, Any]) -> ValidationResult:
        issues: list[ValidationIssue] = []
        question = str(payload.get("question", "")).strip()
        options = payload.get("options", [])
        answer = payload.get("answer")
        if not question:
            issues.append(ValidationIssue("question", "required", "Question text is required"))
        elif len(question) > self.max_text:
            issues.append(ValidationIssue("question", "too_long", "Question exceeds the configured length"))
        if not isinstance(options, Sequence) or isinstance(options, (str, bytes)):
            options = []
            issues.append(ValidationIssue("options", "invalid_type", "Options must be a list"))
        cleaned = [str(option).strip() for option in options if str(option).strip()]
        if not 2 <= len(cleaned) <= self.max_options:
            issues.append(ValidationIssue("options", "invalid_count", "Provide between two and the maximum number of options"))
        if len({item.casefold() for item in cleaned}) != len(cleaned):
            issues.append(ValidationIssue("options", "duplicate", "Options must be unique"))
        if not isinstance(answer, int) or isinstance(answer, bool) or not 0 <= answer < len(cleaned):
            issues.append(ValidationIssue("answer", "out_of_range", "Answer must point to an existing option"))
        normalized = {"question": question, "options": cleaned, "answer": answer}
        return ValidationResult(not issues, tuple(issues), normalized)

    def validate_word(self, value: Any, minimum: int = 2, maximum: int = 24) -> ValidationResult:
        word = str(value or "").strip().casefold()
        issues = []
        if not minimum <= len(word) <= maximum:
            issues.append(ValidationIssue("word", "invalid_length", "Word length is outside the allowed range"))
        if not re.fullmatch(r"[a-z]+(?:'[a-z]+)?", word):
            issues.append(ValidationIssue("word", "invalid_characters", "Word must contain letters and an optional apostrophe"))
        return ValidationResult(not issues, tuple(issues), {"word": word})

    def validate_clue_pair(self, clue: Any, answer: Any) -> ValidationResult:
        clue_text = str(clue or "").strip()
        answer_text = str(answer or "").strip().casefold()
        issues = []
        if len(clue_text) < 4:
            issues.append(ValidationIssue("clue", "too_short", "Clue should contain at least four characters"))
        if not answer_text:
            issues.append(ValidationIssue("answer", "required", "Answer is required"))
        if len(answer_text) > 24:
            issues.append(ValidationIssue("answer", "too_long", "Answer is too long"))
        return ValidationResult(not issues, tuple(issues), {"clue": clue_text, "answer": answer_text})

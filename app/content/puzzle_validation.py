"""Reusable validation rules for community-created WordVerse puzzles."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping
import re
import unicodedata


@dataclass(frozen=True)
class ValidationIssue:
    code: str
    message: str
    path: str
    severity: str = "error"


@dataclass
class ValidationReport:
    issues: list[ValidationIssue] = field(default_factory=list)

    @property
    def valid(self) -> bool:
        return not any(issue.severity == "error" for issue in self.issues)

    @property
    def errors(self) -> list[ValidationIssue]:
        return [issue for issue in self.issues if issue.severity == "error"]

    @property
    def warnings(self) -> list[ValidationIssue]:
        return [issue for issue in self.issues if issue.severity == "warning"]

    def add(self, code: str, message: str, path: str, severity: str = "error") -> None:
        self.issues.append(ValidationIssue(code, message, path, severity))


def normalize_answer(value: str) -> str:
    """Normalize case and Unicode while preserving letters and digits."""
    if not isinstance(value, str):
        raise TypeError("answer must be text")
    decomposed = unicodedata.normalize("NFKD", value.casefold())
    return "".join(char for char in decomposed if char.isalnum())


def validate_common(payload: Mapping[str, Any]) -> ValidationReport:
    report = ValidationReport()
    if not isinstance(payload, Mapping):
        report.add("payload.type", "Puzzle must be an object", "$")
        return report
    title = payload.get("title")
    if not isinstance(title, str) or not title.strip():
        report.add("title.required", "A title is required", "title")
    elif len(title.strip()) > 80:
        report.add("title.length", "Title must be at most 80 characters", "title")
    description = payload.get("description", "")
    if not isinstance(description, str) or len(description) > 500:
        report.add("description.length", "Description must be text under 500 characters", "description")
    difficulty = payload.get("difficulty", "intermediate")
    if difficulty not in {"beginner", "intermediate", "advanced", "expert"}:
        report.add("difficulty.invalid", "Unknown difficulty", "difficulty")
    return report


def validate_word_list(words: Iterable[str], path: str = "words") -> ValidationReport:
    report = ValidationReport()
    if isinstance(words, (str, bytes)) or not isinstance(words, Iterable):
        report.add("words.type", "Words must be a list", path)
        return report
    seen: set[str] = set()
    count = 0
    for index, word in enumerate(words):
        count += 1
        item_path = f"{path}[{index}]"
        if not isinstance(word, str):
            report.add("word.type", "Each word must be text", item_path)
            continue
        normalized = normalize_answer(word)
        if not 2 <= len(normalized) <= 24:
            report.add("word.length", "Words must contain 2 to 24 letters or digits", item_path)
        if not re.fullmatch(r"[\w\- ']+", word, flags=re.UNICODE):
            report.add("word.characters", "Word contains unsupported characters", item_path)
        if normalized in seen:
            report.add("word.duplicate", "Duplicate answer after normalization", item_path, "warning")
        seen.add(normalized)
    if count == 0:
        report.add("words.empty", "At least one word is required", path)
    if count > 100:
        report.add("words.limit", "A puzzle can contain at most 100 words", path)
    return report


def validate_anagram(payload: Mapping[str, Any]) -> ValidationReport:
    report = validate_common(payload)
    answers = payload.get("answers", []) if isinstance(payload, Mapping) else []
    report.issues.extend(validate_word_list(answers, "answers").issues)
    for index, answer in enumerate(answers if isinstance(answers, list) else []):
        if isinstance(answer, str) and len(normalize_answer(answer)) < 3:
            report.add("anagram.short", "Anagram answers should have at least 3 characters", f"answers[{index}]", "warning")
    return report


def validate_word_search(payload: Mapping[str, Any]) -> ValidationReport:
    report = validate_common(payload)
    size = payload.get("grid_size", 10) if isinstance(payload, Mapping) else 0
    if not isinstance(size, int) or isinstance(size, bool) or not 5 <= size <= 20:
        report.add("grid.size", "Grid size must be an integer from 5 to 20", "grid_size")
    words = payload.get("words", []) if isinstance(payload, Mapping) else []
    report.issues.extend(validate_word_list(words).issues)
    if isinstance(words, list) and isinstance(size, int):
        too_long = [i for i, word in enumerate(words) if isinstance(word, str) and len(normalize_answer(word)) > size]
        for index in too_long:
            report.add("grid.word_too_long", "Word cannot fit in the selected grid", f"words[{index}]")
    return report


def validate_multiple_choice(payload: Mapping[str, Any]) -> ValidationReport:
    report = validate_common(payload)
    questions = payload.get("questions", []) if isinstance(payload, Mapping) else []
    if not isinstance(questions, list) or not questions:
        report.add("questions.required", "At least one question is required", "questions")
        return report
    if len(questions) > 50:
        report.add("questions.limit", "At most 50 questions are allowed", "questions")
    for index, question in enumerate(questions):
        path = f"questions[{index}]"
        if not isinstance(question, Mapping):
            report.add("question.type", "Question must be an object", path)
            continue
        prompt = question.get("prompt")
        choices = question.get("choices")
        answer = question.get("answer")
        if not isinstance(prompt, str) or not prompt.strip():
            report.add("question.prompt", "Question prompt is required", path + ".prompt")
        if not isinstance(choices, list) or not 2 <= len(choices) <= 6:
            report.add("question.choices", "Provide between 2 and 6 choices", path + ".choices")
        elif any(not isinstance(choice, str) or not choice.strip() for choice in choices):
            report.add("question.choice_text", "Choices must be non-empty text", path + ".choices")
        elif answer not in choices:
            report.add("question.answer", "Correct answer must match one of the choices", path + ".answer")
    return report


def combine_reports(*reports: ValidationReport) -> ValidationReport:
    combined = ValidationReport()
    for report in reports:
        combined.issues.extend(report.issues)
    return combined

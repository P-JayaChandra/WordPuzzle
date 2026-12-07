"""Offline query parsing and ranking for the local WordVerse dictionary."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Mapping
import re
import unicodedata


@dataclass(frozen=True)
class SearchResult:
    word: str
    definition: str
    score: float
    match_type: str


def normalize_query(value: str) -> str:
    value = unicodedata.normalize("NFKC", str(value)).casefold().strip()
    return re.sub(r"\s+", " ", value)


def tokenize_query(value: str) -> list[str]:
    return re.findall(r"[\w']+", normalize_query(value), flags=re.UNICODE)


def rank_dictionary(query: str, entries: Iterable[Mapping], limit: int = 10) -> list[SearchResult]:
    normalized = normalize_query(query)
    if not normalized:
        return []
    if limit < 0:
        raise ValueError("limit cannot be negative")
    tokens = set(tokenize_query(normalized))
    results = []
    for entry in entries:
        word = str(entry.get("word", ""))
        definition = str(entry.get("definition", ""))
        candidate = normalize_query(word)
        body = normalize_query(definition)
        score = 0.0
        match_type = "related"
        if candidate == normalized:
            score, match_type = 1.0, "exact"
        elif candidate.startswith(normalized):
            score, match_type = 0.85, "prefix"
        elif normalized in candidate:
            score, match_type = 0.7, "substring"
        else:
            body_tokens = set(tokenize_query(body))
            overlap = len(tokens & body_tokens)
            if overlap:
                score = min(0.6, overlap / max(1, len(tokens)) * 0.6)
                match_type = "definition"
        if score:
            results.append(SearchResult(word, definition, round(score, 4), match_type))
    return sorted(results, key=lambda item: (-item.score, item.word.casefold()))[:limit]


def filter_by_length(entries: Iterable[Mapping], minimum: int = 1, maximum: int = 30) -> list[Mapping]:
    if minimum < 1 or maximum < minimum:
        raise ValueError("invalid length range")
    return [entry for entry in entries if minimum <= len(str(entry.get("word", ""))) <= maximum]


def filter_by_initial(entries: Iterable[Mapping], initial: str) -> list[Mapping]:
    letter = normalize_query(initial)
    if len(letter) != 1:
        raise ValueError("initial must be one character")
    return [entry for entry in entries if normalize_query(entry.get("word", "")).startswith(letter)]

"""Offline linguistic algorithms: Prefix Trie, Levenshtein fuzzy search, Soundex, and Wordle entropy ranking."""

from __future__ import annotations

from collections import Counter
from typing import Iterable


class TrieNode:
    """Single node in an uppercase alphabetic prefix Trie."""

    __slots__ = ("children", "is_end")

    def __init__(self) -> None:
        self.children: dict[str, TrieNode] = {}
        self.is_end: bool = False


class WordTrie:
    """In-memory prefix and wildcard pattern matching index for offline dictionary words."""

    def __init__(self, words: Iterable[str] = ()) -> None:
        self.root = TrieNode()
        self.size = 0
        for w in words:
            self.insert(w)

    def insert(self, word: str) -> None:
        token = word.strip().upper()
        if not token:
            return
        node = self.root
        for ch in token:
            if ch not in node.children:
                node.children[ch] = TrieNode()
            node = node.children[ch]
        if not node.is_end:
            node.is_end = True
            self.size += 1

    def contains(self, word: str) -> bool:
        token = word.strip().upper()
        node = self.root
        for ch in token:
            node = node.children.get(ch)
            if node is None:
                return False
        return node.is_end

    def starts_with(self, prefix: str, limit: int = 30) -> list[str]:
        """Return sorted words sharing `prefix` up to `limit`."""
        pref = prefix.strip().upper()
        node = self.root
        for ch in pref:
            node = node.children.get(ch)
            if node is None:
                return []
        results: list[str] = []
        self._collect(node, list(pref), results, limit)
        return results

    def match_pattern(self, pattern: str, limit: int = 30) -> list[str]:
        """Match words against a pattern where '?' matches any single letter (e.g. 'S?A?K')."""
        pat = pattern.strip().upper()
        if not pat:
            return []
        results: list[str] = []
        self._match_dfs(self.root, pat, 0, [], results, limit)
        return results

    def _collect(self, node: TrieNode, path: list[str], out: list[str], limit: int) -> None:
        if len(out) >= limit:
            return
        if node.is_end:
            out.append("".join(path))
        for ch in sorted(node.children):
            if len(out) >= limit:
                return
            path.append(ch)
            self._collect(node.children[ch], path, out, limit)
            path.pop()

    def _match_dfs(
        self,
        node: TrieNode,
        pattern: str,
        idx: int,
        path: list[str],
        out: list[str],
        limit: int,
    ) -> None:
        if len(out) >= limit:
            return
        if idx == len(pattern):
            if node.is_end:
                out.append("".join(path))
            return
        ch = pattern[idx]
        if ch == "?":
            for child_ch in sorted(node.children):
                path.append(child_ch)
                self._match_dfs(node.children[child_ch], pattern, idx + 1, path, out, limit)
                path.pop()
        else:
            child = node.children.get(ch)
            if child is not None:
                path.append(ch)
                self._match_dfs(child, pattern, idx + 1, path, out, limit)
                path.pop()


def levenshtein_distance(a: str, b: str) -> int:
    """Compute Levenshtein edit distance between two uppercase strings."""
    s1 = a.upper()
    s2 = b.upper()
    if len(s1) < len(s2):
        s1, s2 = s2, s1
    if not s2:
        return len(s1)

    previous = list(range(len(s2) + 1))
    for i, c1 in enumerate(s1, start=1):
        current = [i]
        for j, c2 in enumerate(s2, start=1):
            insertions = previous[j] + 1
            deletions = current[j - 1] + 1
            substitutions = previous[j - 1] + (0 if c1 == c2 else 1)
            current.append(min(insertions, deletions, substitutions))
        previous = current
    return previous[-1]


def fuzzy_suggest(query: str, lexicon: Iterable[str], max_distance: int = 2, limit: int = 8) -> list[tuple[str, int]]:
    """Suggest closest dictionary words sorted by edit distance."""
    target = query.strip().upper()
    if not target:
        return []
    matches: list[tuple[str, int]] = []
    for candidate in lexicon:
        up = candidate.strip().upper()
        if abs(len(up) - len(target)) > max_distance:
            continue
        dist = levenshtein_distance(target, up)
        if dist <= max_distance:
            matches.append((up, dist))
    matches.sort(key=lambda item: (item[1], item[0]))
    return matches[:limit]


def soundex(word: str) -> str:
    """Compute 4-character American Soundex phonetic code."""
    token = "".join(ch for ch in word.upper() if ch.isalpha())
    if not token:
        return "0000"
    table = {
        **dict.fromkeys("BFPV", "1"),
        **dict.fromkeys("CGJKQSXZ", "2"),
        **dict.fromkeys("DT", "3"),
        "L": "4",
        **dict.fromkeys("MN", "5"),
        "R": "6",
    }
    first = token[0]
    digits: list[str] = []
    prev_code = table.get(first, "")
    for ch in token[1:]:
        code = table.get(ch, "")
        if code and code != prev_code:
            digits.append(code)
        if ch not in "HW":
            prev_code = code
    return (first + "".join(digits) + "000")[:4]


def rank_wordle_openers(five_letter_words: Iterable[str], top_n: int = 12) -> list[dict[str, object]]:
    """Score 5-letter words by positional letter frequency and unique-letter coverage."""
    words = [w.strip().upper() for w in five_letter_words if len(w.strip()) == 5]
    if not words:
        return []

    pos_counts = [Counter(w[i] for w in words) for i in range(5)]
    global_counts = Counter(ch for w in words for ch in set(w))
    total = float(len(words))

    scored: list[dict[str, object]] = []
    for w in words:
        unique_chars = set(w)
        pos_score = sum(pos_counts[i][w[i]] / total for i in range(5))
        coverage_score = sum(global_counts[ch] / total for ch in unique_chars)
        diversity_bonus = 0.35 if len(unique_chars) == 5 else 0.0
        total_score = round((pos_score * 45.0) + (coverage_score * 55.0) + (diversity_bonus * 20.0), 2)
        scored.append(
            {
                "word": w,
                "score": total_score,
                "unique_letters": len(unique_chars),
            }
        )
    scored.sort(key=lambda item: (-float(item["score"]), str(item["word"])))
    return scored[:top_n]

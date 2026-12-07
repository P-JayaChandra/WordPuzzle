"""Pure single-elimination tournament bracket construction and progression."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable


@dataclass
class Match:
    match_id: str
    round_number: int
    slot_number: int
    player_a: str | None = None
    player_b: str | None = None
    winner: str | None = None
    score_a: int | None = None
    score_b: int | None = None
    next_match_id: str | None = None

    @property
    def complete(self) -> bool:
        return self.winner is not None


@dataclass
class Bracket:
    tournament_id: str
    matches: list[Match] = field(default_factory=list)
    champion: str | None = None

    def match(self, match_id: str) -> Match:
        for item in self.matches:
            if item.match_id == match_id:
                return item
        raise KeyError(match_id)

    def record_result(self, match_id: str, winner: str, score_a: int, score_b: int) -> Match:
        match = self.match(match_id)
        if match.complete:
            raise ValueError("match result is already recorded")
        if match.player_a is None or match.player_b is None:
            raise ValueError("match does not have two players")
        if winner not in {match.player_a, match.player_b}:
            raise ValueError("winner must be one of the match players")
        if score_a < 0 or score_b < 0 or score_a == score_b:
            raise ValueError("scores must be non-negative and cannot tie")
        expected = match.player_a if score_a > score_b else match.player_b
        if expected != winner:
            raise ValueError("winner does not match the submitted scores")
        match.score_a, match.score_b, match.winner = score_a, score_b, winner
        if match.next_match_id:
            target = self.match(match.next_match_id)
            if target.player_a is None:
                target.player_a = winner
            elif target.player_b is None:
                target.player_b = winner
            else:
                raise ValueError("next match is already full")
        else:
            self.champion = winner
        return match

    def standings(self) -> dict:
        return {
            "champion": self.champion,
            "completed_matches": sum(match.complete for match in self.matches),
            "total_matches": len(self.matches),
            "rounds": max((match.round_number for match in self.matches), default=0),
        }


def _next_power_of_two(value: int) -> int:
    result = 1
    while result < value:
        result *= 2
    return result


def build_bracket(tournament_id: str, participants: Iterable[str]) -> Bracket:
    players = [str(player).strip() for player in participants]
    if len(players) < 2:
        raise ValueError("at least two participants are required")
    if any(not player for player in players):
        raise ValueError("participant identifiers cannot be empty")
    if len(set(players)) != len(players):
        raise ValueError("participant identifiers must be unique")
    if len(players) > 128:
        raise ValueError("a bracket supports at most 128 participants")

    capacity = _next_power_of_two(len(players))
    players.extend([None] * (capacity - len(players)))
    matches: list[Match] = []
    previous_round: list[str] = []
    round_number = 1
    slot_count = capacity // 2

    while slot_count:
        current_round: list[str] = []
        for slot in range(slot_count):
            match_id = f"R{round_number}M{slot + 1}"
            next_id = f"R{round_number + 1}M{slot // 2 + 1}" if slot_count > 1 else None
            if round_number == 1:
                a, b = players[slot * 2], players[slot * 2 + 1]
            else:
                a = b = None
            matches.append(Match(match_id, round_number, slot + 1, a, b, next_match_id=next_id))
            current_round.append(match_id)
        previous_round = current_round
        slot_count //= 2
        round_number += 1

    bracket = Bracket(tournament_id, matches)
    # Automatic byes are advanced in a deterministic pass.
    for match in list(bracket.matches):
        if (match.player_a is None) != (match.player_b is None):
            match.winner = match.player_a or match.player_b
            if match.next_match_id:
                target = bracket.match(match.next_match_id)
                if target.player_a is None:
                    target.player_a = match.winner
                else:
                    target.player_b = match.winner
            else:
                bracket.champion = match.winner
    return bracket

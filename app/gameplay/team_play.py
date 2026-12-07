"""Team creation and cooperative objective contribution tracking."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Mapping

@dataclass
class Team:
    team_id: str
    name: str
    owner_id: str
    capacity: int = 8
    members: set[str] = field(default_factory=set)
    contributions: dict[str,int] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.team_id or not self.owner_id or self.capacity<1:
            raise ValueError("Team identity and positive capacity are required")
        self.members.add(self.owner_id)

    def add_member(self, player_id: str) -> bool:
        if not player_id or player_id in self.members or len(self.members)>=self.capacity:
            return False
        self.members.add(player_id)
        return True

    def remove_member(self, player_id: str, actor_id: str) -> bool:
        if actor_id!=self.owner_id or player_id==self.owner_id or player_id not in self.members:
            return False
        self.members.remove(player_id)
        self.contributions.pop(player_id,None)
        return True

    def contribute(self, player_id: str, points: int) -> int:
        if player_id not in self.members:
            raise PermissionError("Only team members can contribute")
        if points<0:
            raise ValueError("Contribution cannot be negative")
        self.contributions[player_id]=self.contributions.get(player_id,0)+points
        return self.contributions[player_id]

    @property
    def total_contribution(self) -> int:
        return sum(self.contributions.values())

    def standings(self) -> list[tuple[str,int]]:
        return sorted(self.contributions.items(),key=lambda item:(-item[1],item[0]))

def merge_team_scores(scores: Mapping[str,int]) -> int:
    if any(value<0 for value in scores.values()):
        raise ValueError("Scores cannot be negative")
    return sum(scores.values())

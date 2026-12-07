"""Quest objectives, progress updates and reward eligibility."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Mapping

@dataclass(frozen=True)
class QuestObjective:
    objective_id: str
    metric: str
    target: int
    description: str

    def __post_init__(self) -> None:
        if self.target<=0:
            raise ValueError("Objective target must be positive")

@dataclass(frozen=True)
class QuestDefinition:
    quest_id: str
    title: str
    objectives: tuple[QuestObjective,...]
    xp_reward: int = 0
    coin_reward: int = 0

    def __post_init__(self) -> None:
        if not self.quest_id or not self.objectives:
            raise ValueError("Quest needs an identifier and at least one objective")
        if self.xp_reward<0 or self.coin_reward<0:
            raise ValueError("Rewards cannot be negative")

@dataclass
class QuestState:
    quest_id: str
    progress: dict[str,int] = field(default_factory=dict)
    claimed: bool = False

    def update(self, objective_id: str, amount: int = 1) -> int:
        if amount<0:
            raise ValueError("Progress amount cannot be negative")
        self.progress[objective_id]=self.progress.get(objective_id,0)+amount
        return self.progress[objective_id]

    def completed(self, definition: QuestDefinition) -> bool:
        return all(self.progress.get(item.objective_id,0)>=item.target for item in definition.objectives)

    def percentage(self, definition: QuestDefinition) -> float:
        total=sum(item.target for item in definition.objectives)
        earned=sum(min(item.target,self.progress.get(item.objective_id,0)) for item in definition.objectives)
        return round(earned*100/total,2) if total else 0.0

    def claim(self, definition: QuestDefinition) -> tuple[int,int]:
        if self.claimed or not self.completed(definition):
            raise ValueError("Quest is incomplete or rewards have already been claimed")
        self.claimed=True
        return definition.xp_reward,definition.coin_reward

def build_daily_quest_set(day_key: str) -> list[QuestDefinition]:
    suffix=day_key.replace("-","")
    return [
        QuestDefinition(f"{suffix}-rounds","Warm-up",(QuestObjective("rounds","rounds",3,"Complete three rounds"),),45,10),
        QuestDefinition(f"{suffix}-accuracy","Precision",(QuestObjective("correct","correct",15,"Answer fifteen questions correctly"),),60,15),
        QuestDefinition(f"{suffix}-study","Study time",(QuestObjective("minutes","minutes",10,"Practice for ten minutes"),),50,12),
    ]

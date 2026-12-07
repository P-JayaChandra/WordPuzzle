"""Recall-practice queue with interval scheduling and mastery tracking."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Iterable

@dataclass
class RecallCard:
    card_id: str
    prompt: str
    answer: str
    due_date: date
    interval_days: int = 0
    ease: float = 2.5
    repetitions: int = 0
    lapses: int = 0

    def review(self, quality: int, reviewed_on: date | None = None) -> date:
        if not 0<=quality<=5:
            raise ValueError("quality must be from zero to five")
        today=reviewed_on or date.today()
        self.ease=max(1.3,self.ease+(0.1-(5-quality)*(0.08+(5-quality)*0.02)))
        if quality<3:
            self.repetitions=0
            self.interval_days=1
            self.lapses+=1
        else:
            self.repetitions+=1
            if self.repetitions==1:
                self.interval_days=1
            elif self.repetitions==2:
                self.interval_days=6
            else:
                self.interval_days=max(1,round(self.interval_days*self.ease))
        self.due_date=today+timedelta(days=self.interval_days)
        return self.due_date

class RecallQueue:
    def __init__(self, cards: Iterable[RecallCard] = ()) -> None:
        items=list(cards)
        self.cards={card.card_id:card for card in items}
        if len(self.cards)!=len(items):
            raise ValueError("Recall card identifiers must be unique")

    def add(self, card: RecallCard) -> None:
        if card.card_id in self.cards:
            raise ValueError("Card already exists")
        self.cards[card.card_id]=card

    def due(self, on: date | None = None, limit: int = 50) -> list[RecallCard]:
        day=on or date.today()
        if limit<1:
            raise ValueError("limit must be positive")
        return sorted((card for card in self.cards.values() if card.due_date<=day),key=lambda card:(card.due_date,card.lapses,card.card_id))[:limit]

    def review(self, card_id: str, quality: int, on: date | None = None) -> date:
        card=self.cards.get(card_id)
        if card is None:
            raise KeyError(card_id)
        return card.review(quality,on)

    def summary(self, on: date | None = None) -> dict[str,int]:
        day=on or date.today()
        return {"total":len(self.cards),"due":sum(card.due_date<=day for card in self.cards.values()),"mastered":sum(card.repetitions>=5 for card in self.cards.values()),"lapses":sum(card.lapses for card in self.cards.values())}

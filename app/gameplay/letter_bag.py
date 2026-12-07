"""Letter-rack utilities for anagram and word-connect modes."""
from __future__ import annotations
from collections import Counter
from random import Random
from typing import Iterable

def can_form(candidate: str, rack: str) -> bool:
    needed=Counter(char for char in candidate.casefold() if char.isalpha())
    available=Counter(char for char in rack.casefold() if char.isalpha())
    return all(available[char]>=count for char,count in needed.items())

def rack_signature(rack: str) -> str:
    return "".join(sorted(char for char in rack.casefold() if char.isalpha()))

class LetterBag:
    def __init__(self, distribution: dict[str,int] | None = None, seed: int | str = 0) -> None:
        self.distribution=distribution or {"a":9,"b":2,"c":2,"d":4,"e":12,"f":2,"g":3,"h":2,"i":9,"j":1,"k":1,"l":4,"m":2,"n":6,"o":8,"p":2,"q":1,"r":6,"s":4,"t":6,"u":4,"v":2,"w":2,"x":1,"y":2,"z":1}
        if any(len(letter)!=1 or count<0 for letter,count in self.distribution.items()):
            raise ValueError("Distribution must map single letters to non-negative counts")
        self.rng=Random(str(seed))
        self.tiles=[letter for letter,count in self.distribution.items() for _ in range(count)]

    def draw(self, count: int) -> str:
        if count<0:
            raise ValueError("count cannot be negative")
        if count>len(self.tiles):
            raise ValueError("Not enough tiles in bag")
        return "".join(self.rng.sample(self.tiles,count))

    def possible_words(self, words: Iterable[str], rack: str, minimum: int = 2) -> list[str]:
        found={word.casefold() for word in words if len(word)>=minimum and can_form(word,rack)}
        return sorted(found,key=lambda word:(-len(word),word))

    def score(self, word: str, length_bonus: int = 5) -> int:
        if not word.isalpha() or length_bonus<0:
            raise ValueError("Word must contain letters and bonus cannot be negative")
        letter_values={"a":1,"b":3,"c":3,"d":2,"e":1,"f":4,"g":2,"h":4,"i":1,"j":8,"k":5,"l":1,"m":3,"n":1,"o":1,"p":3,"q":10,"r":1,"s":1,"t":1,"u":1,"v":4,"w":4,"x":8,"y":4,"z":10}
        return sum(letter_values.get(char.casefold(),0) for char in word)+max(0,len(word)-4)*length_bonus

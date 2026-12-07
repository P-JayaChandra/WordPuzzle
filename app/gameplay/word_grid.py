"""Grid construction and placement helpers for word-search puzzles."""
from __future__ import annotations
from dataclasses import dataclass
from random import Random
from typing import Iterable, Sequence

DIRECTIONS = ((0,1),(1,0),(1,1),(1,-1),(0,-1),(-1,0),(-1,-1),(-1,1))

@dataclass(frozen=True)
class Placement:
    word: str
    row: int
    column: int
    delta_row: int
    delta_column: int

    def cells(self) -> tuple[tuple[int,int], ...]:
        return tuple((self.row+i*self.delta_row,self.column+i*self.delta_column) for i in range(len(self.word)))

class WordGridBuilder:
    def __init__(self, size: int, seed: int | str = 0, alphabet: str = "ABCDEFGHIJKLMNOPQRSTUVWXYZ") -> None:
        if size < 4 or not alphabet:
            raise ValueError("Grid size must be at least four and alphabet cannot be empty")
        self.size=size
        self.rng=Random(str(seed))
        self.alphabet=alphabet
        self.grid=[["" for _ in range(size)] for _ in range(size)]
        self.placements=[]

    def _fits(self, word: str, row: int, col: int, dr: int, dc: int) -> bool:
        for offset,char in enumerate(word):
            r,c=row+dr*offset,col+dc*offset
            if not (0<=r<self.size and 0<=c<self.size):
                return False
            existing=self.grid[r][c]
            if existing and existing != char:
                return False
        return True

    def _write(self, word: str, row: int, col: int, dr: int, dc: int) -> None:
        for offset,char in enumerate(word):
            self.grid[row+dr*offset][col+dc*offset]=char
        self.placements.append(Placement(word,row,col,dr,dc))

    def place(self, word: str, attempts: int = 300) -> Placement | None:
        normalized="".join(char for char in word.upper() if char.isalpha())
        if len(normalized)<2 or len(normalized)>self.size:
            return None
        directions=list(DIRECTIONS)
        self.rng.shuffle(directions)
        for _ in range(attempts):
            dr,dc=self.rng.choice(directions)
            row=self.rng.randrange(self.size)
            col=self.rng.randrange(self.size)
            if self._fits(normalized,row,col,dr,dc):
                self._write(normalized,row,col,dr,dc)
                return self.placements[-1]
        return None

    def fill(self) -> list[list[str]]:
        for row in range(self.size):
            for col in range(self.size):
                if not self.grid[row][col]:
                    self.grid[row][col]=self.rng.choice(self.alphabet)
        return [line[:] for line in self.grid]

    def build(self, words: Iterable[str]) -> tuple[list[list[str]], list[Placement]]:
        for word in sorted(set(words),key=lambda item:-len(item)):
            self.place(word)
        return self.fill(),list(self.placements)

def locate_word(grid: Sequence[Sequence[str]], word: str) -> list[tuple[int,int]]:
    target=word.upper()
    if not target or not grid:
        return []
    rows=len(grid); cols=len(grid[0])
    if any(len(row)!=cols for row in grid):
        raise ValueError("Grid must be rectangular")
    for r in range(rows):
        for c in range(cols):
            for dr,dc in DIRECTIONS:
                cells=[]
                for i,char in enumerate(target):
                    rr,cc=r+dr*i,c+dc*i
                    if not (0<=rr<rows and 0<=cc<cols) or str(grid[rr][cc]).upper()!=char:
                        break
                    cells.append((rr,cc))
                if len(cells)==len(target):
                    return cells
    return []

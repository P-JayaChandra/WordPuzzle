"""Word-chain graph construction and shortest-path solving."""
from __future__ import annotations
from collections import defaultdict, deque
from typing import Iterable

def one_letter_apart(first: str, second: str) -> bool:
    a=first.casefold(); b=second.casefold()
    return len(a)==len(b) and sum(x!=y for x,y in zip(a,b))==1

class WordGraph:
    def __init__(self, words: Iterable[str]) -> None:
        self.words=frozenset(word.casefold() for word in words if word.isalpha())
        self._buckets=defaultdict(set)
        for word in self.words:
            for index in range(len(word)):
                self._buckets[word[:index]+"*"+word[index+1:]].add(word)

    def neighbors(self, word: str) -> set[str]:
        normalized=word.casefold()
        found=set()
        for index in range(len(normalized)):
            found.update(self._buckets.get(normalized[:index]+"*"+normalized[index+1:],()))
        found.discard(normalized)
        return found

    def shortest_path(self, start: str, goal: str, max_depth: int = 20) -> list[str]:
        source=start.casefold(); target=goal.casefold()
        if len(source)!=len(target):
            raise ValueError("Word-chain endpoints must have equal length")
        if source==target:
            return [source]
        if source not in self.words or target not in self.words:
            return []
        queue=deque([source]); parent={source:None}; depth={source:0}
        while queue:
            current=queue.popleft()
            if depth[current]>=max_depth:
                continue
            for neighbor in sorted(self.neighbors(current)):
                if neighbor in parent:
                    continue
                parent[neighbor]=current
                depth[neighbor]=depth[current]+1
                if neighbor==target:
                    path=[target]
                    while parent[path[-1]] is not None:
                        path.append(parent[path[-1]])
                    return list(reversed(path))
                queue.append(neighbor)
        return []

    def connected_component(self, start: str, limit: int = 1000) -> set[str]:
        source=start.casefold()
        if source not in self.words:
            return set()
        seen={source}; queue=deque([source])
        while queue and len(seen)<limit:
            current=queue.popleft()
            for neighbor in self.neighbors(current):
                if neighbor not in seen:
                    seen.add(neighbor); queue.append(neighbor)
                    if len(seen)>=limit:
                        break
        return seen

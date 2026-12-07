"""Safe dictionary import parsing and normalized duplicate reporting."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Iterable
import csv
import io
import re

@dataclass(frozen=True)
class ImportedWord:
    word: str
    definition: str
    category: str
    difficulty: int

@dataclass(frozen=True)
class ImportReport:
    accepted: tuple[ImportedWord,...]
    rejected: tuple[tuple[int,str],...]
    duplicates: tuple[str,...]

def parse_word_csv(raw: str, maximum_rows: int = 10000) -> ImportReport:
    if len(raw.encode("utf-8"))>2_000_000:
        raise ValueError("Import exceeds the 2 MB size limit")
    reader=csv.DictReader(io.StringIO(raw))
    required={"word","definition","category","difficulty"}
    if not reader.fieldnames or not required.issubset({name.strip().casefold() for name in reader.fieldnames}):
        raise ValueError("CSV requires word, definition, category and difficulty columns")
    accepted=[]; rejected=[]; duplicates=[]; seen=set()
    for row_number,row in enumerate(reader,start=2):
        if row_number>maximum_rows+1:
            raise ValueError("Import contains too many rows")
        normalized={str(key).strip().casefold():str(value or "").strip() for key,value in row.items()}
        word=normalized.get("word","").casefold()
        definition=normalized.get("definition","")
        category=normalized.get("category","general")
        try:
            difficulty=int(normalized.get("difficulty","1"))
        except ValueError:
            rejected.append((row_number,"difficulty_not_integer")); continue
        if not re.fullmatch(r"[a-z]+(?:'[a-z]+)?",word):
            rejected.append((row_number,"invalid_word")); continue
        if not definition or len(definition)>1000:
            rejected.append((row_number,"invalid_definition")); continue
        if not 1<=difficulty<=5:
            rejected.append((row_number,"difficulty_out_of_range")); continue
        if word in seen:
            duplicates.append(word); continue
        seen.add(word)
        accepted.append(ImportedWord(word,definition,category or "general",difficulty))
    return ImportReport(tuple(accepted),tuple(rejected),tuple(duplicates))

# WordVerse LOC status

## Current verified counts

Production counter:

```bash
python scripts/count_production_loc.py
```

- **Application source counted by the production counter:** 26,535 LOC across 212 files.
- **Existing application logic before this expansion:** 16,417 LOC.
- **Expanded puzzle bank:** 10,118 counted Python source lines, containing 10,000 playable puzzle records plus the read-only access API.
- **Tests, scripts, dependencies, caches and `app/generated_catalog/` are excluded by the production counter.**

Whole-project counter:

```bash
python scripts/count_source_loc.py
```

- Application source: 108,321 LOC across 313 files.
- Tests: 1,880 LOC across 32 files.
- Scripts: 1,539 LOC across 7 files.
- **Total first-party LOC: 111,740.**

## Puzzle bank expansion

`app/data/puzzle_bank_expanded.py` contains 10,000 stable-ID puzzle records derived from the existing `app/data/words_master.json` vocabulary. It includes 1,000 records for each of ten modes:

1. Definition multiple choice
2. Letter scramble
3. Reversed word
4. Missing vowels
5. Missing consonants
6. Example sentence blank
7. First-letter clue
8. Last-letter clue
9. Letter-count clue
10. Category and definition clue

Every record contains four unique choices, including the correct answer, an explanation, a category, and a difficulty level. The module provides deterministic daily selection, lookup, filtering, sampling, and statistics.

**Counting note:** the 10,000 puzzle records are application content stored as Python literals. They increase source LOC, but they are not 10,000 lines of new algorithmic logic. The actual new access API is roughly 118 counted source lines. This distinction is intentional so LOC reporting stays transparent.

## Verification

- 10,000 records loaded and validated successfully.
- All ten modes contain exactly 1,000 records.
- Six focused puzzle-bank tests passed.
- All project Python files are AST-parsed before packaging.
- Full Flask-backed suite still requires dependencies from `requirements.txt`.

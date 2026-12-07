# WordVerse Puzzle Lab

Puzzle Lab is a standard-library-only collection of offline puzzle algorithms.
It introduces reusable services without requiring API keys, network calls, or
additional runtime dependencies.

## Included systems

- **Word ladders:** indexed neighbor lookup, shortest-path solving, deterministic
  puzzle selection, move validation, and hidden solution state.
- **Cryptograms:** substitution alphabet creation, case/punctuation-preserving
  encoding, partial decoding, repeated-letter pattern matching, and game state.
- **Pangram hunt:** seven-letter rack generation, center-letter constraints,
  dictionary validation, pangram bonuses, and non-revealing hints.
- **Anagram chains:** frequency-signature indexing, grouped discovery, chain
  generation, and answer-state management.
- **Word pattern analysis:** letter profiles, repetition signatures, rack search,
  palindrome/pangram detection, frequency tables, and crossword candidate filters.
- **Daily packs:** date-seeded challenge manifests and idempotent completion tracking.

## Example

```python
from app.puzzle_lab import WordLadderSolver

solver = WordLadderSolver(["COLD", "CORD", "CARD", "WARD", "WARM"])
print(solver.shortest_path("COLD", "WARM"))
```

All word data is supplied by the application. The package does not download
word lists or make external requests.

## Tests

Run the isolated package tests with:

```bash
python -m pytest tests/unit/puzzle_lab -q
```

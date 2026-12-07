# WordVerse — Final Expansion Release (Milestone 6)

## Release intent

This release consolidates a broad set of offline-first capabilities into the existing Milestone 5 project. It is a substantial functional expansion, not a claim that the 150,000 LOC target has been reached.

## New domain systems

| Area | Implementation |
|---|---|
| Vocabulary learning | SM-2-inspired spaced repetition, due-card ordering, summaries, and offline state merge |
| Puzzle studio | Shared puzzle validation for anagrams, word searches, and multiple-choice packs |
| Recommendations | Explainable offline game ranking using preferences, history, time, and difficulty |
| Tournaments | Single-elimination bracket generation, byes, score validation, progression, and standings |
| Offline sync | Immutable event IDs, duplicate detection, validation, deterministic ordering, and progress folding |
| Content packs | Manifest parsing, safe relative paths, file size limits, SHA-256 verification, and archive inspection |
| Analytics | Weekly cohort retention, conversion funnels, engagement segments, and event frequency |
| Accessibility | Screen-reader labels, timer/score announcements, and keyboard/grid navigation helpers |
| Community moderation | Puzzle quality triage, report prioritization, and report resolution state |
| Rewards | Idempotent XP awards and daily caps |
| Classroom tools | Time-bounded lesson plans, assignment distribution, and completion summaries |
| Daily challenges | Stable offline seeds and reproducible challenge keys |
| Privacy | Allowlisted user exports and import validation that rejects sensitive fields |
| Dictionary | Offline query normalization, ranking, length filters, and initial filters |

## HTTP API

The application factory registers the `expansion` blueprint under `/api/v2`.

- `GET /api/v2/health` — expansion readiness
- `GET /api/v2/daily/<slug>?date=YYYY-MM-DD` — deterministic daily seed
- `POST /api/v2/puzzles/validate/anagram` — validate an anagram puzzle draft
- `POST /api/v2/puzzles/validate/word_search` — validate a word-search draft
- `POST /api/v2/puzzles/validate/multiple_choice` — validate a quiz draft

Puzzle validation endpoints do not publish or save submitted content. POST endpoints remain subject to the app's CSRF configuration.

## Command line

Run from the project root:

```bash
python scripts/wordverse_tools.py daily-seed --game wordle --date 2026-12-07
python scripts/wordverse_tools.py validate-puzzle --kind anagram --file puzzle.json
python scripts/wordverse_tools.py inspect-pack --archive starter-pack.zip
```

## Validation

- 27 focused unit tests for the new pure-Python domain services passed.
- Python source syntax is checked separately across the project.
- Flask integration tests for the new endpoints were not executed in this environment because Flask and Flask-Login are not installed here. Install `requirements.txt` before running the complete web test suite.
- Archive integrity is checked before delivery.
- No API keys or external AI services are required by these additions.

## LOC policy and status

The repository's `scripts/count_source_loc.py` is the source of truth. It counts nonblank, non-comment lines from first-party Python/HTML/JS/CSS under `app`, `tests`, and `scripts`; it excludes dependency folders, caches, vendor code, blank lines, and comment-only lines.

**Measured total: 18,215 first-party LOC.**

The 150,000 LOC target is not yet met. Remaining: 131,785 LOC. Reaching that number responsibly requires additional substantial product development and end-to-end verification; this release does not manufacture LOC using duplicate code, generated filler, or copied libraries.

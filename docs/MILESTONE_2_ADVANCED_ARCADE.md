# WordVerse Milestone 2 — Advanced Arcade Engines

## Scope delivered

Milestone 2 adds an independent Arcade Plus collection alongside the original eight game engines.

### New playable modes

- **Vowel Rescue:** restore the vowels hidden from a word.
- **Odd One Out:** identify the item that does not share the group's category.
- **Definition Detective:** select the word matching an offline definition.
- **Word Chain:** submit a known offline word beginning with the previous word's final letter.
- **Word Morph:** reproduce a one-letter-at-a-time word path.

### Supporting systems

- Four difficulty tiers and transparent score multipliers.
- Bounded hint progression.
- A round lifecycle state machine with attempt limits.
- Daily date-seeded game selection and repeatable daily puzzle generation.
- Adaptive difficulty recommendation from recent outcomes.
- XP, rank progression, and streak helpers.
- A responsive browser interface with JSON endpoints.
- Offline word content only; no API keys or network dictionary calls.

## Routes

- `GET /arcade-plus/`
- `POST /arcade-plus/api/start`
- `POST /arcade-plus/api/answer`
- `POST /arcade-plus/api/hint`

The answer key and explanatory solution are removed from the initial public puzzle response. The server retains the private puzzle in the signed Flask session.

## Verification

Run the pure engine suite:

```bash
pytest tests/unit/advanced_games -q
```

Run route tests and the full project suite after installing `requirements.txt`:

```bash
pytest tests/integration/test_arcade_plus_routes.py -q
pytest
```

## Notes

The browser interface uses the existing Flask-WTF CSRF token and sends it in the `X-CSRFToken` request header. The game content is curated and local. Word Chain validates responses against the offline word bank. Word Morph validates every adjacent pair in the submitted path.

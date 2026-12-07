# WordVerse — Ultimate Word Puzzle Gaming Platform

WordVerse is a full-stack, 100% offline word puzzle gaming platform built with **Python 3**, **Flask**, **Flask-SQLAlchemy**, **Flask-Login**, **Werkzeug**, **SQLite**, **Bootstrap 5**, and **ES6+ JavaScript**.

No external AI APIs, no paid APIs, and no API keys are required. Every puzzle generator, word validator, crossword builder, sound synthesizer, and leaderboard ranking runs locally.

## Key Features

- **8 Playable Puzzle Games:**
  1. **Wordle Challenge** — 5-letter hidden word in 6 attempts with Green/Yellow/Grey feedback, virtual + physical keyboard, daily challenge, hints.
  2. **Word Search** — Dynamic grids (8×8 to 14×14) with horizontal, vertical, diagonal, and reverse-direction words.
  3. **Word Connect** — Circular letter wheel across escalating levels with target + bonus dictionary words.
  4. **Anagram Master** — Multi-stage scrambled word rearrangement with attempt tracking and definition/prefix hints.
  5. **Crossword Puzzle** — Algorithmically generated intersecting grids with numbered Across & Down clues, square checks, and cell hints.
  6. **Spelling Challenge** — Incomplete word prompts paired with plausible orthographic distractors under timed rounds.
  7. **Word Scramble** — Consecutive rapid unscrambling with streak multipliers.
  8. **Vocabulary Quiz** — Synonyms, antonyms, word meanings, and missing letters MCQs with 50/50 hints.
- **Authentication & Security:** Registration with local security questions for offline password recovery, PBKDF2/scrypt password hashing, login rate limiting, CSRF protection, guest play mode, role-based admin access control, and 12 local SVG avatars.
- **Progression & Social:** XP curve, level titles, 16+ achievement badges, daily/weekly streaks, deterministic Daily & Weekly Challenges, and SQLite-powered Global, Weekly, Monthly, and Friends leaderboards.
- **Admin Command Center:** User management, word lexicon CRUD, category & difficulty stats, achievement & announcement management, audit logs, and CSV exports.
- **Accessibility & Localization:** High-contrast mode, reduced-motion mode, large tiles, Web Audio synthesized SFX with mute toggle, and English/Spanish/French UI packs.

## Installation & Running Locally

```powershell
# 1. Create and activate virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment (optional; defaults work out of the box)
copy .env.example .env

# 4. Initialize and seed the SQLite database
python scripts/init_db.py

# 5. Start the WordVerse server
python run.py
```

Open `http://127.0.0.1:5000` in your browser.

### Seeded Demo Accounts
- **Player Account:** `scholar` / `ScholarPlayer2026!`
- **Admin Account:** `admin` / `AdminWordVerse2026!`

## Running Automated Tests

```powershell
.\venv\Scripts\pytest.exe tests -v --cov=app
```

## Project Documentation
- [Architecture Overview](docs/ARCHITECTURE.md)
- [Database Schema](docs/DATABASE_SCHEMA.md)
- [Game Rules & Scoring](docs/GAME_RULES.md)
- [Security Design](docs/SECURITY.md)
- [Phase Progress & LOC Report](PROGRESS.md)

## Puzzle Lab expansion (Milestone 1)

The first expansion milestone adds an offline Puzzle Lab at `/puzzle-lab/` for
signed-in players. It includes a word-ladder shortest-path solver, lexical word
analysis, letter-rack search, and a deterministic daily challenge manifest.
The algorithms are implemented in `app/puzzle_lab/` and use the bundled local
word dictionary; they do not call external APIs or require API keys.

Run the isolated Puzzle Lab unit tests with:

```bash
python -m pytest --confcutdir=tests/unit/puzzle_lab tests/unit/puzzle_lab -q
```

For the full application test suite, install `requirements.txt` first and run
`python -m pytest tests -v`.


## Arcade Plus (Milestone 2)

Five additional offline mini-games are available at `/arcade-plus/`:

- Vowel Rescue
- Odd One Out
- Definition Detective
- Word Chain
- Word Morph

Arcade Plus includes hints, difficulty-aware scoring, a daily puzzle rotation,
adaptive difficulty helpers, XP/rank utilities, and server-side SQLite round
storage. It uses the local word bank and does not require API keys.

See `docs/MILESTONE_2_ADVANCED_ARCADE.md` and `MILESTONE_2_REPORT.md`.


## Community Hub (Milestone 3)

Signed-in players can open `/community/` to find friends, manage requests,
create or join WordVerse clubs, post on club walls, and view a privacy-aware
activity feed. Public clubs can be joined directly; private clubs require an
invite code. All community data is stored in the local application database.

See `docs/MILESTONE_3_COMMUNITY.md` and `MILESTONE_3_REPORT.md`.


## Long-term engineering roadmap

See `docs/150K_LOC_ROADMAP.md` for the 150,000 first-party LOC development plan and milestone acceptance criteria.


## Platform Analytics (Milestone 4)

Administrators can open `/admin/analytics` for 7-, 14-, 30-, 90-, and 365-day
reports covering daily activity, active players, new accounts, game-mode
performance, difficulty distribution, top players, and admin audit activity.
Game-mode summaries can be exported as CSV. Reports are calculated locally
from WordVerse's SQLite database and require no external analytics API.

See `MILESTONE_4_REPORT.md` and `LOC_STATUS.md`.


## Security & Quality Hardening (Milestone 5)

Milestone 5 strengthens request boundaries without adding any external service dependency:

- Guest sessions are created through CSRF-protected POST requests rather than state-changing GET links.
- Login redirect targets are restricted to same-origin relative paths.
- Client IP parsing validates addresses and ignores `X-Forwarded-For` unless `TRUST_PROXY_HEADERS=True` is explicitly enabled behind a trusted proxy.
- Responses include additional browser security headers and requests are limited to 2 MiB by default.
- Regression tests cover redirect validation, proxy-header trust, security headers, and guest-session method behavior.

For a reverse-proxy deployment, enable `TRUST_PROXY_HEADERS=True` only when the proxy overwrites forwarded headers. See `docs/SECURITY.md` and `MILESTONE_5_REPORT.md`.


## Final Expansion Release (Milestone 6)

The latest release adds offline-first vocabulary scheduling, puzzle authoring validation,
explainable game recommendations, tournament brackets, sync event merging, verified
content-pack manifests, retention analytics, accessibility helpers, moderation triage,
an idempotent XP ledger, classroom lesson planning, deterministic daily challenges,
privacy-safe data export, dictionary search helpers, `/api/v2` endpoints, and CLI tools.

See `MILESTONE_6_FINAL_EXPANSION_REPORT.md` and `LOC_STATUS.md` for details and verified
source-line counts. The 150,000 LOC target is not yet reached; the latest measured total
is 18,215 first-party LOC.

## 100K LOC expansion note

This package reaches 100,001 counted first-party LOC. A large portion is generated catalog-rule scaffolding in `app/generated_catalog/`, not independently implemented product functionality. See `LOC_STATUS.md` before treating the LOC figure as a measure of feature completeness.


## Production gameplay services expansion

The `app/gameplay/` package contains reusable production services for session
state, scoring, adaptive difficulty, hints, deterministic puzzle selection,
domain events, achievements, daily rotation, validation, statistics,
matchmaking, replay, content packs, leaderboards, word grids, letter bags,
recall practice, quests, fair-play signals, seasons, teams, dictionary imports,
and rate limiting.

Measure application source while excluding generated catalog scaffolding:

```powershell
python scripts/count_production_loc.py
```

See `LOC_STATUS.md` for the verified production-only file and LOC totals.


## Production gameplay expansion

See `MILESTONE_7_PRODUCTION_GAMEPLAY_REPORT.md` for the new gameplay service package, production-only LOC count, and verification notes.

## Milestone 8 — 10K puzzle bank

See `MILESTONE_8_10K_PUZZLE_BANK_REPORT.md` for the 10,000-record vocabulary puzzle bank, usage API, LOC breakdown, and test results.

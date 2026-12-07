# WordVerse System Architecture

WordVerse uses a modular Flask application factory (`create_app`) separated cleanly into domain layers:

1. **Configuration & Bootstrap (`config/`, `app/__init__.py`, `manage.py`)**
   - Environment-based configuration (`DevelopmentConfig`, `TestingConfig`, `ProductionConfig`).
   - Rotating file + console logging (`config/logging_config.py`).
   - SQLite `PRAGMA foreign_keys=ON` enforced on every connection in `app/extensions.py`.

2. **Persistence Layer (`app/models/`)**
   - 18 SQLite tables across `user.py`, `word.py`, `game.py`, `progression.py`, and `admin.py`.

3. **Offline Word Engine (`app/word_engine/`)**
   - `OfflineLexicon`: Loads `app/data/words_master.json` (1,221 curated words) and syncs categories & words into SQLite.
   - `WordValidator`: Dictionary lookup, difficulty classification, multiset letter verification, anagram checking, anti-repeat recent-word filtering, and orthographic distractor generation.
   - `WordGenerator`: Stratified difficulty selection, deterministic RNG support, subword discovery, and MCQ distractor creation.

4. **Game Engine Layer (`app/games/`)**
   - `BaseGameEngine` defines `create_initial_state`, `public_state` (never leaking secrets prior to completion), and `process_action`.
   - Eight specialized engines (`wordle.py`, `word_search.py`, `word_connect.py`, `anagram.py`, `crossword.py`, `spelling.py`, `word_scramble.py`, `vocab_quiz.py`) registered in `registry.py`.

5. **Business Services (`app/services/`)**
   - `XPService`, `StreakService`, `AchievementService`, `LeaderboardService`, `AnalyticsService`, and `i18n_service`.

6. **Presentation & Controllers (`app/routes/`, `app/auth/`, `app/admin/`, `app/templates/`, `app/static/`)**
   - Server-rendered Jinja2 templates styled with vendored Bootstrap 5 + custom dark navy glassmorphism CSS (`theme.css`, `games.css`).
   - Shared `WordVerseGameShell` (`game_shell.js`) + `WordVerseSound` (`sound.js`) + 8 dedicated game UI controllers.

## Puzzle Lab domain package

`app/puzzle_lab/` is a standard-library-only domain layer for advanced offline
word puzzles. It is deliberately separate from Flask request handling so the
algorithms can be tested without a web server. The Flask adapter is
`app/routes/puzzle_lab.py`; it exposes authenticated, read-only tools that use
the bundled word corpus. No endpoint calls an external service.

The domain package contains word-ladder graph search, substitution cryptograms,
pangram rack validation, anagram signature indexing, word-pattern analysis,
and deterministic daily-pack construction. Public-state methods omit solution
material until the relevant round is complete.

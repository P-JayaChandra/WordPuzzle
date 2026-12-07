# WordVerse SQLite Database Schema

WordVerse persists all data in normalized SQLite tables with foreign keys, check constraints, and query indexes:

| Table | Purpose | Key Relationships |
|---|---|---|
| `users` | Registered, guest, and admin accounts | Root identity for profiles, settings, sessions, scores |
| `user_profiles` | Display name, bio, avatar, XP, level, aggregates | `user_id -> users.id` (1:1) |
| `user_settings` | Audio, difficulty, locale, accessibility preferences | `user_id -> users.id` (1:1) |
| `friendships` | Accepted/pending friend links | `user_id`, `friend_id -> users.id` |
| `login_attempts` | Persistent login attempt log for rate limiting | Indexed by `(identifier, ip_address, attempted_at)` |
| `word_categories` | Semantic word categories | `words.category_id -> word_categories.id` |
| `words` | Offline word lexicon with meanings, synonyms, antonyms | `category_id -> word_categories.id` |
| `games` | Registry of the 8 WordVerse game modes | Parent of sessions, scores, statistics, challenges |
| `game_sessions` | Active, paused, and completed puzzle states | `user_id -> users.id`, `game_id -> games.id` |
| `game_scores` | Final score, XP earned, accuracy, duration | `session_id -> game_sessions.id` |
| `game_statistics` | Per-user per-game personal bests & win streaks | Unique `(user_id, game_id)` |
| `achievements` | Earnable badge definitions & criteria thresholds | Parent of `user_achievements` |
| `user_achievements` | Unlocked badges per player | Unique `(user_id, achievement_id)` |
| `daily_challenges` | Deterministic daily/weekly seed slots | Unique `(challenge_date, challenge_type, game_id)` |
| `user_streaks` | Current & longest daily/weekly streaks | `user_id -> users.id` (1:1) |
| `leaderboards` | Materialized ranking snapshots | Unique `(period, metric, user_id)` |
| `announcements` | Platform banners & notices | `created_by -> users.id` |
| `admin_logs` | Immutable audit trail for admin operations | `admin_user_id -> users.id` |

# WordVerse — 150,000 First-Party LOC Roadmap

The 150,000 LOC figure is a long-term engineering target. It is not a reason to pad files,
repeat code, generate meaningless classes, or count dependencies. Each checkpoint must
represent a coherent user-facing feature set, documented business rules, automated tests,
and maintainable first-party implementation.

## Current baseline

- Milestone 2: 15,637 measured first-party lines.
- Milestone 3: 16,470 measured first-party lines.
- Milestone 3 net growth: 833 lines.
- Remaining to target: 133,530 lines.

The included counter reports non-empty, non-comment lines in first-party Python, HTML,
JavaScript, and CSS. It excludes vendor assets, dependencies, caches, JSON data, docs,
and generated binaries.

## Planned engineering milestones

| Milestone | Planned scope | Indicative cumulative checkpoint |
|---|---|---:|
| 1–2 | Core game platform and Arcade Plus | 15.6k |
| 3 | Friends, clubs, and social activity | 16.5k |
| 4 | Async challenges, matchmaking, match rooms, reconnect and rematch | 23k |
| 5 | Bracket tournaments, seasons, events, anti-cheat checks and rewards | 32k |
| 6 | WordVerse Academy, guided learning paths, placement and review plans | 44k |
| 7 | Puzzle Studio, validation, publishing, collections and creator insights | 57k |
| 8 | Player analytics, reports, cohort insights and personal improvement plans | 71k |
| 9 | Offline puzzle generation, rule-based difficulty and content quality tools | 86k |
| 10 | Admin operations, moderation queues, audit trails and abuse reporting | 101k |
| 11 | Localization, accessibility, keyboard navigation and assistive experiences | 119k |
| 12 | Expanded game catalog, integration coverage, performance and reliability tooling | 150k |

These are planning checkpoints, not guaranteed LOC counts. If a milestone is complete with
less code, the smaller result is preferred over unnecessary implementation.

## Engineering acceptance criteria for each milestone

1. A concise feature specification and explicit non-goals.
2. Database constraints and migration/upgrade considerations.
3. Service-layer rules independent of route handlers.
4. Authenticated routes with CSRF protection for browser mutations.
5. Responsive UI with empty, loading, success, and error states.
6. Unit tests for service rules and edge cases.
7. Integration tests for route permissions and persistence.
8. Security review for authorization, validation, privacy, and abuse cases.
9. Offline operation and no API keys unless a future requirement explicitly changes.
10. LOC measurement using the same counter and a milestone report.

## Next milestone: Milestone 4

Implement asynchronous friend challenges and matchmaking using database-backed state
and short polling. Include queue expiry, idempotent joining, match ownership, turn deadlines,
server-side scoring validation, disconnect/reconnect state, rematches, and match history.
Avoid claiming real-time websocket delivery until a websocket server is actually implemented.

# WordVerse: phased expansion brief

You are continuing an existing Flask + SQLite word-puzzle application. Read the existing source, README, PROGRESS.md, and LOC_STATUS.md before changing anything. Preserve working behavior and database compatibility.

## Non-negotiable constraints
- No API keys, paid APIs, or required cloud services.
- Do not overwrite the project with a fresh scaffold.
- Do not create filler, duplicated modules, repeated comments, or artificial line padding.
- Do not count virtual environments, caches, compiled files, or vendored libraries as authored LOC.
- Implement and test one coherent feature set at a time.
- Keep the application runnable after every phase.

## Expansion sequence
1. Audit existing routes, models, game engines, templates, and tests. Produce a gap report; do not duplicate completed features.
2. Add advanced puzzle generation: constraint-based crossword generation, reproducible seeded puzzles, difficulty calibration, solvability checks, and puzzle-quality metrics.
3. Add game variants with independent rules and tests: themed Wordle, timed word search, word ladders, cryptograms, letter-box puzzles, word chains, missing-vowel puzzles, and custom daily sets.
4. Add a local multiplayer subsystem with rooms, turn state, reconnection handling, match history, and abuse-resistant validation. Do not require an external service; document local-network limitations.
5. Add a content-authoring studio with import/export, validation, preview, version history, and rollback.
6. Add learning tools: spaced repetition scheduling, vocabulary notebooks, personal word lists, review queues, and progress reports.
7. Add accessibility: keyboard-only flows, screen-reader labels, focus management, reduced motion, contrast presets, and automated accessibility checks.
8. Add localization infrastructure and offline language packs, including language-specific validation rules rather than merely translating labels.
9. Add analytics services and dashboards for session trends, difficulty balance, puzzle quality, retention metrics, and exports.
10. Expand tests with property-based tests, edge-case matrices, security tests, migration tests, and browser-level interaction tests where available.
11. Update architecture docs, threat model, database docs, and operator instructions.

## Required delivery after each phase
- List files added/changed and explain their purpose.
- Run the full test suite and report exact results; never claim tests passed unless executed.
- Run static checks and fix regressions.
- Generate a fresh LOC report using `scc`, excluding `.venv`, `venv`, caches, build artifacts, databases, logs, and vendor dependencies.
- Report Python, JavaScript, HTML, CSS, tests, data, and documentation separately.
- Continue until the requested project scope is genuinely implemented. The 150,000+ LOC figure is a long-term target, not permission to manufacture filler.

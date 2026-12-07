# WordVerse — Milestone 4: Analytics & Administration

## Delivered

1. Added a dedicated, role-protected `/admin/analytics` report page.
2. Added selectable 7, 14, 30, 90, and 365-day reporting windows.
3. Added daily completed-round activity series, active-player counts, XP totals, and player counts.
4. Added period-bounded KPIs: rounds, wins, win rate, new registered accounts, average score, and average accuracy.
5. Added game-mode performance breakdowns with plays, wins, average score, accuracy, and duration.
6. Added difficulty distribution and top-player summaries.
7. Added audit-action aggregation for the selected reporting window.
8. Added CSV export at `/admin/analytics/export`.
9. Added an Analytics entry to the existing admin navigation.
10. Added integration tests for authorization, period handling, and CSV output.

## Implementation notes

- Analytics are calculated from existing WordVerse SQLAlchemy models and the local SQLite database.
- No external analytics provider, API key, or paid service is used.
- The reporting endpoints require the existing `admin_required` protection.
- Date windows are allow-listed to 7, 14, 30, 90, and 365 days.
- Empty datasets return zero-valued metrics and empty report tables rather than failing.

## Verification

- Python AST parsing: passed for all project Python files.
- Jinja template parsing: passed for all HTML templates.
- Database-backed Flask integration tests: included but not executed in this environment because Flask, Flask-SQLAlchemy, and Flask-WTF are not installed here.
- Run locally after installing requirements:

```bash
python -m pip install -r requirements.txt
python -m pytest tests/integration/test_admin_analytics.py -v
python -m pytest tests/integration/test_admin_routes.py -v
python -m pytest tests -v
python scripts/count_source_loc.py
```

## LOC

The count below uses the repository's existing `scripts/count_source_loc.py` policy: non-empty, non-comment physical lines in first-party Python, HTML, JavaScript, and CSS under `app`, `tests`, and `scripts`. It excludes data files, documentation, dependencies, caches, and binary assets.

150,000 LOC remains the overall project target; this milestone does not claim that target has been reached.

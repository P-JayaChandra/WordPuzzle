# WordVerse — Milestone 5 Report

## Theme: Security & Quality Hardening

Milestone 5 builds directly on Milestone 4 and retains all previous game, community, tournament, administration, and analytics features. The work focuses on practical security boundaries in authentication and HTTP request handling.

## Delivered

1. **POST-only guest creation** — changed `/auth/guest` to accept POST only. Landing and login pages now submit CSRF-token-bearing forms, preventing crawlers and cross-site GET navigation from creating guest accounts.
2. **Safe login redirects** — introduced `is_safe_redirect_target` to reject absolute/protocol-relative destinations, backslashes, control characters, and non-path schemes.
3. **Trusted client IP policy** — `get_client_ip` validates addresses with `ipaddress`. Forwarded headers are ignored by default and used only when `TRUST_PROXY_HEADERS=True` is deliberately configured behind a trusted proxy.
4. **Browser security headers** — added Permissions-Policy, Cross-Origin-Opener-Policy, X-Permitted-Cross-Domain-Policies, and a stricter Referrer-Policy while retaining existing protections.
5. **Request size boundary** — set `MAX_CONTENT_LENGTH` to 2 MiB by default.
6. **Regression coverage** — added tests for redirect validation, proxy trust behavior, invalid IP handling, response headers, and POST-only guest creation. Updated the existing guest flow test to use POST.

## Verification

- ZIP integrity: verified after packaging.
- Python AST parse: run across all project Python files.
- LOC counter: run using `scripts/count_source_loc.py`.
- Flask integration tests: not executed in the packaging runtime because Flask, Flask-SQLAlchemy, and Flask-WTF are not installed. Install `requirements.txt` and run `python -m pytest tests -v`.

## LOC status

- Milestone 4: 16,706 first-party source lines.
- Milestone 5: 16,776 first-party source lines.
- Added: 70 measured code lines.
- Remaining to the 150,000 target: 133,224 lines.

LOC counts use the project's counter and exclude blank/comment-only lines, documentation, generated data, dependencies, and third-party assets. The 150,000 LOC target is not yet reached.

## Deployment note

Keep `TRUST_PROXY_HEADERS=False` unless a trusted reverse proxy overwrites forwarded headers. Use a strong environment-provided `SECRET_KEY`, production configuration, and HTTPS for deployment.

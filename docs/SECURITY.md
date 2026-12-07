# WordVerse Security Architecture

1. **Password & Recovery Security**
   - Passwords hashed via Werkzeug (`generate_password_hash` / `check_password_hash`).
   - Password recovery uses local security questions whose normalized answers are hashed identically—no plaintext answers are stored or rendered.
2. **Authentication & Rate Limiting**
   - Persistent `login_attempts` tracking enforces configurable attempt caps per identifier and IP address, returning HTTP `429` when exceeded.
   - `Flask-Login` configured with `session_protection = "strong"` and `HttpOnly`, `SameSite=Lax` cookies.
3. **CSRF & Input Validation**
   - Global `CSRFProtect` active across all forms and JSON gameplay endpoints (`X-CSRFToken` header).
   - Server-side validation on usernames, emails, passwords, word tokens, grid coordinates, and integer bounds.
4. **Role-Based Access Control (RBAC)**
   - `@admin_required` enforces authenticated `role == "admin"` on every `/admin/*` endpoint and records actions in `admin_logs`.
5. **CSV & SQL Injection Protection**
   - All database access uses SQLAlchemy parameterized queries.
   - CSV exports neutralize leading `=`, `+`, `-`, `@` spreadsheet formula prefixes.
6. **Security Headers & Error Handling**
   - Sets `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, and `Referrer-Policy: same-origin`.
   - Custom error templates (`403`, `404`, `429`, `500`) prevent stack-trace leakage.


## Milestone 5 hardening notes

### Client address handling

The application does not trust `X-Forwarded-For` by default. This prevents a direct client from choosing the IP address used by login throttling. Set `TRUST_PROXY_HEADERS=True` only when WordVerse is deployed behind a reverse proxy that strips client-supplied forwarded headers and writes its own. The selected address is parsed with Python's `ipaddress` module; malformed values fall back to loopback.

### State-changing guest entry

Guest account creation is a POST-only action protected by Flask-WTF CSRF. The landing and login pages render forms with CSRF tokens. GET requests no longer create database accounts or sessions.

### Redirect validation

Post-login `next` destinations must be relative same-origin paths. Absolute URLs, protocol-relative URLs, backslash-containing targets, control characters, and non-path schemes are rejected.

### Browser and request boundaries

Responses add `Permissions-Policy`, `Cross-Origin-Opener-Policy`, `X-Permitted-Cross-Domain-Policies`, and a stricter `Referrer-Policy`, while retaining the existing content-type and frame protections. `MAX_CONTENT_LENGTH` defaults to 2 MiB; deployments that accept larger uploads should explicitly review and adjust it.

### Operational checklist

- Use a unique, high-entropy `SECRET_KEY` outside source control.
- Set `FLASK_ENV=production` and serve over HTTPS.
- Keep `SESSION_COOKIE_SECURE=True` in production.
- Do not enable trusted proxy headers unless the proxy configuration is controlled.
- Install dependencies and run the full test suite before deployment.

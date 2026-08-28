# Industry Standards Hardening and Humanization Design

**Date:** 2026-08-27  
**Status:** Approved in chat; awaiting spec-file review before implementation

## Goal

Bring the Northstar Internal Services QA portfolio to a safer, more predictable,
and more human-readable baseline by addressing the 17 reviewed issues across
security, authentication, WebSockets, persistence, deployment, tests,
performance tooling, documentation, and UI copy.

## Scope and non-goals

In scope are the 17 issues reported by the full-project CodeRabbit review,
including the security and reliability gaps they expose, plus the approved
copy and branding consistency pass. The JMeter UUID finding is corrected to use
the valid zero-argument `${__UUID()}` built-in in a per-iteration JSR223
preprocessor; its `search_marker` variable is reused by the create and search
requests. Broad product changes, new business features, and unrelated
refactors are out of scope.

## Design

### 1. Configuration and secrets

- Make `SECRET_KEY` required and enforce a minimum length suitable for signed
  sessions. Application startup must fail clearly when it is missing or too
  short.
- Update all test fixtures to use an explicit test-only key. Keep Render's
  generated secret behavior, make Docker Compose require an explicitly supplied
  key, and make Kubernetes consume a separately managed Secret rather than a
  ConfigMap or committed value.
- Ignore `.env` variants while preserving `.env.example`.

### 2. Browser authentication and WebSockets

- Remove the token from the WebSocket query string and from rendered HTML.
- Authenticate browser WebSockets with the existing `qafusion_session`
  HttpOnly cookie. Require a same-origin `Origin` header whose host matches the
  request host before validating the session claims.
- Keep the bearer-token API contract unchanged. Update the manual Postman
  WebSocket reference to use a session cookie and document how to obtain it.
- Always remove a connection in a `finally` block, including cancellation and
  unexpected receive errors.
- Deliver events concurrently with a bounded per-client timeout; stale or
  failed clients go through the existing disconnect path.
- Reconnect in the browser only for transient close codes, with the existing
  bounded retry delays for eligible failures.

### 3. Authentication service behavior

- Verify a password against a fixed valid dummy hash when the email is absent,
  preserving the same invalid-credentials response for both paths.
- Raise a domain-level duplicate-user error for normalized duplicate emails;
  map it to an HTTP conflict in the API and an understandable form error in
  the server-rendered flow.

### 4. Cache, reset, and schema consistency

- Store serialized memory-cache values with expiry timestamps, remove expired
  entries on read, and preserve Redis-compatible TTL semantics.
- Wrap demo reset deletion and reseeding in one transaction so a failure rolls
  back the complete reset.
- Add versioned Alembic migrations for the `tickets.service_area` column,
  constraint, default, and index. Preserve SQLite compatibility and make
  application startup apply migrations after creating a new empty schema.

### 5. Deployment and test reliability

- Change the SQLite Kubernetes demo to one replica and document that shared
  storage/database plus a distributed event bus are required before scaling.
- Keep the dynamically bound UI-test socket alive through server startup and
  pass it to Uvicorn so another process cannot claim the port.
- Add regression tests for every behavior change, including secret validation,
  cookie/origin WebSockets, cleanup and timeout behavior, duplicate users,
  dummy-hash timing path, memory TTL, atomic reset, migrations, reconnect
  policy, and test-server startup.

### 6. Performance assets and humanization

- Make the JMeter README create a unique or empty result directory per run.
- Use JMeter's zero-argument `${__UUID()}` function in a per-iteration marker
  initializer, then reuse `${search_marker}` for the created ticket and filtered
  search; add an asset-level regression check for this data flow.
- Use **Northstar Internal Services** as the user-facing product name and
  **request** / **Business impact** as the user-facing vocabulary. Preserve
  `tickets` and `priority` in API/database contracts for compatibility, and
  explain that mapping in documentation.
- Align design-system copy, templates, tests, README, and Postman descriptions;
  remove QA-meta wording from user-facing helper text where it does not help a
  user complete a task. Reformat dense templates only where touched.

## Error handling and compatibility

- Missing configuration produces an actionable startup error rather than a
  usable insecure default.
- Invalid WebSocket origin/session closes with a stable authentication/policy
  code and no sensitive detail.
- Duplicate users return a stable conflict response without changing existing
  users.
- Existing REST bearer authentication and public demo credentials remain
  compatible for local portfolio flows; only browser WebSocket transport moves
  to the session cookie.

## Verification strategy

1. Establish a clean baseline on `fix/industry-standards`.
2. For each task, write a failing regression test, implement the smallest fix,
   and run the covering test file.
3. Run Ruff and the complete non-UI, API/contract/WebSocket/database, asset,
   and UI suites.
4. Validate Alembic upgrade behavior on SQLite and a MySQL-compatible test
   configuration where available.
5. Re-run the full CodeRabbit review and verify the corrected JMeter UUID
   function and per-iteration marker data flow if it reappears.

## Files expected to change

- Configuration/deployment: `.gitignore`, `.env.example`, `app/config.py`,
  `docker-compose.yml`, `k8s/deployment.yaml`, `k8s/configmap.yaml`,
  `k8s/README.md`, `Dockerfile`, `pyproject.toml`.
- Runtime behavior: `app/api/websocket.py`, `app/static/app.js`,
  `app/web/routes.py`, `app/templates/base.html`, `app/services/auth.py`,
  `app/services/cache.py`, `app/services/events.py`, `app/services/seed.py`,
  `app/database.py`, plus Alembic migration files.
- Tests/assets/docs: relevant files under `tests/`, `postman/`, `performance/`,
  `docs/`, and `README.md`.

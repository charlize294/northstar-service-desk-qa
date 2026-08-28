# Industry Standards Hardening and Humanization Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (- [ ]) syntax for tracking.

**Goal:** Bring the Northstar Internal Services QA portfolio to a safer, more predictable, and more human-readable baseline by fixing all 17 reviewed findings without changing the public tickets and priority contracts.

**Architecture:** Keep FastAPI, SQLAlchemy, and the existing bearer-token REST API, while moving browser WebSocket authentication to the HttpOnly session cookie with same-origin checks. Use an idempotent Alembic revision for schema evolution, preserve the in-process/Redis cache boundary, and keep demo reset and seed operations transactional. Treat templates, Postman, JMeter, Kubernetes, and recruiter documentation as one user-facing vocabulary surface.

**Tech Stack:** Python 3.12, FastAPI, Pydantic Settings, SQLAlchemy 2, Alembic, SQLite/MySQL, Redis, Uvicorn, Jinja2, browser WebSocket API, pytest, Playwright, Postman, JMeter, Docker Compose, Kubernetes YAML.

**Spec:** docs/superpowers/specs/2026-08-27-industry-standards-hardening-design.md

## Global Constraints

- SECRET_KEY is required and must be at least 32 characters; missing or short values fail startup with an actionable validation error.
- Browser WebSockets use qafusion_session HttpOnly cookie and a same-origin Origin; bearer authentication remains unchanged for REST.
- Invalid WebSocket origin/session closes with stable authentication/policy codes and no sensitive detail.
- Duplicate normalized emails raise a domain conflict and produce HTTP 409 in the API.
- Memory-cache expiry matches Redis TTL behavior; demo reset deletion and reseeding commit as one transaction.
- SQLite Kubernetes demo runs one replica; scaling requires shared storage/database and a distributed event bus.
- JMeter uses the zero-argument ${__UUID()} function in a per-iteration marker initializer, with ${search_marker} reused by create and search requests.
- User-facing branding is Northstar Internal Services; user-facing terms are request and Business impact. API/database fields tickets and priority stay compatible.

---

### Task 1: Harden configuration and deployment secrets

**Files:** Modify .gitignore, .env.example, app/config.py, docker-compose.yml, k8s/deployment.yaml, k8s/configmap.yaml, k8s/README.md, tests/unit/test_config.py, tests/conftest.py, tests/assets/test_ci_k8s_assets.py, and tests/api/test_auth_api.py.

**Interfaces:** Settings.secret_key is a str validated with Field(min_length=32), and the default app_name is Northstar Internal Services. The pod reads SECRET_KEY from a separately managed Kubernetes Secret and the demo Deployment has one replica.

- [ ] Write failing tests for short/missing secret validation, the Northstar health name, .env variant ignore rules, Compose required interpolation, a Secret reference, and replicas == 1.
~~~python
from pydantic import ValidationError
import pytest
from app.config import Settings

def test_secret_key_is_required_and_long_enough():
    with pytest.raises(ValidationError, match="secret_key"):
        Settings(app_env="test", secret_key="too-short")

def test_default_product_name_is_northstar():
    assert Settings(app_env="test", secret_key="t" * 32).app_name == "Northstar Internal Services"
~~~
- [ ] Run python -m pytest tests/unit/test_config.py tests/assets/test_ci_k8s_assets.py -q and confirm failure.
- [ ] Remove the insecure secret default, use Field(min_length=32), ignore .env and .env.* while allowing .env.example, and put a long non-secret placeholder in .env.example. Make Compose use ${SECRET_KEY:?Set SECRET_KEY before starting Compose}. Keep Render generateValue true. Replace the Kubernetes secret environment entry with valueFrom.secretKeyRef, keep safe values in ConfigMap, set replicas to 1, and document kubectl create secret generic plus the SQLite scaling limitation.
- [ ] Update every test Settings instance to use an explicit 32-character test-only key and update the health assertion.
- [ ] Run focused tests and commit.

~~~text
python -m pytest tests/unit/test_config.py tests/unit/test_app_startup.py tests/assets/test_ci_k8s_assets.py tests/api/test_auth_api.py -q
git add .gitignore .env.example app/config.py docker-compose.yml k8s tests
git commit -m "fix: require explicit runtime secrets"
~~~

### Task 2: Make authentication timing and duplicate-user behavior explicit

**Files:** Modify app/services/auth.py, app/main.py, app/web/routes.py, tests/unit/test_auth_service.py, tests/api/test_authorization_api.py, and tests/api/test_web_pages.py.

**Interfaces:** create_user raises DuplicateUserError(ValueError) for a normalized duplicate. authenticate always calls verify_password, using a fixed valid dummy scrypt hash for a missing email. The API maps DuplicateUserError to 409 and the HTML flow renders an understandable form error.

- [ ] Add failing unit/API/HTML tests for dummy-hash verification on an absent email, HTTP 409, and duplicate form feedback.
~~~python
def test_duplicate_email_is_a_domain_conflict():
    with make_seeded_session() as session:
        admin = authenticate(session, "admin@qafusion.demo", "Demo123!")
        with pytest.raises(DuplicateUserError, match="already exists"):
            create_user(session, admin, email=" AGENT@QAFUSION.DEMO ", name="Other", role="agent", password="Demo123!")
~~~
- [ ] Run the focused tests and confirm failure.
- [ ] Define _DUMMY_PASSWORD_HASH as the valid scrypt value scrypt$00112233445566778899aabbccddeeff$2130ce473762dcaa8676b24ae8ef2b9e4b8382c2b1f49d8d6ff6dd8392d381e581bb891366fa807d7dde50fa582f6c99d44c29b63ecf5087e59e0b51be7d2943. Select the stored hash or this constant and always verify. Raise DuplicateUserError instead of returning an existing user; register a 409 handler and catch it in web_create_user while preserving the form context.
- [ ] Run tests and commit.

~~~text
python -m pytest tests/unit/test_auth_service.py tests/api/test_authorization_api.py tests/api/test_web_pages.py -q
git add app/services/auth.py app/main.py app/web/routes.py tests
git commit -m "fix: harden credential and duplicate-user handling"
~~~

### Task 3: Make the memory cache honor TTL

**Files:** Modify app/services/cache.py and tests/unit/test_cache.py.

**Interface:** MemoryCache values are serialized JSON plus a monotonic expiry timestamp. Expired or non-positive-TTL reads return None and remove the entry; Redis behavior is unchanged.

- [ ] Add a failing test with a monkeypatched monotonic clock.
~~~python
@pytest.mark.asyncio
async def test_memory_cache_expires_values_at_the_requested_ttl(monkeypatch):
    now = [100.0]
    monkeypatch.setattr("app.services.cache.time.monotonic", lambda: now[0])
    cache = MemoryCache()
    await cache.set("tickets", "1", {"id": 1}, ttl_seconds=5)
    assert await cache.get("tickets", "1") == {"id": 1}
    now[0] = 105.0
    assert await cache.get("tickets", "1") is None
~~~
- [ ] Run the test to verify failure, then store json.dumps(value) with time.monotonic() plus ttl_seconds, check expiry before decoding, and pop expired keys.
- [ ] Run all cache tests and commit.

~~~text
python -m pytest tests/unit/test_cache.py -q
git add app/services/cache.py tests/unit/test_cache.py
git commit -m "fix: enforce memory cache expiration"
~~~

### Task 4: Harden event fan-out and browser WebSocket authentication

**Files:** Modify app/api/websocket.py, app/services/events.py, app/static/app.js, app/web/routes.py, app/templates/base.html, tests/websocket/test_ticket_events.py, tests/api/test_web_pages.py, postman/QAFusion.websocket.postman_collection.json, postman/local.postman_environment.json, and postman/README.md.

**Interfaces:** GET /ws/tickets has no query credential. It validates a same-origin Origin against Host before the qafusion_session cookie claims and database role. Invalid session closes 4401; rejected origin closes 4403; accepted sockets always disconnect in finally. Event sends run concurrently with a 2-second per-client timeout. Browser reconnects only for transient codes 1006, 1011, 1012, 1013, and 1015.

- [ ] Add failing tests for cookie-authenticated broadcast, missing/invalid cookie, origin mismatch, finally cleanup, concurrent timeout cleanup, and absence of token query strings in HTML/JavaScript.
~~~python
def test_cookie_authenticated_websocket_receives_ticket_event(client, agent_headers, seeded_ticket):
    login = client.post("/login", data={"email": "agent@qafusion.demo", "password": "Demo123!"})
    assert login.status_code == 303
    with client.websocket_connect("/ws/tickets", headers={"Origin": "http://testserver"}) as socket:
        response = client.patch(f"/api/tickets/{seeded_ticket.id}", headers=agent_headers, json={"status": "in_progress"})
        assert response.status_code == 200
        assert socket.receive_json()["status"] == "in_progress"
~~~
- [ ] Run the focused tests and confirm failure.
- [ ] Remove the token parameter; read websocket.cookies, compare parsed Origin host/port with Host, validate claims and role, close with only 4401/4403, and wrap the receive loop in except WebSocketDisconnect plus finally disconnect.
- [ ] Change TicketEventManager.publish to snapshot recipients, gather helpers that wrap send_json in asyncio.wait_for(timeout=2), and disconnect all failures after sends complete.
- [ ] Remove ws_token from template_context and body markup. Start app.js only when the realtime region exists, connect to the cookie-authenticated /ws/tickets path, and stop on normal/auth/policy close codes. Update the manual Postman asset to send Cookie qafusion_session={{sessionCookie}}, add sessionCookie to the environment, and document obtaining it from a browser /login session.
- [ ] Run backend and asset tests and commit.

~~~text
python -m pytest tests/websocket tests/api/test_web_pages.py tests/assets/test_api_performance_assets.py -q
git add app/api/websocket.py app/services/events.py app/static/app.js app/web app/templates tests postman
git commit -m "fix: secure and resilient browser realtime sessions"
~~~

### Task 5: Make demo reset atomic

**Files:** Modify app/services/seed.py, app/main.py, scripts/reset_demo.py, tests/unit/test_seed.py, tests/unit/test_reset_demo_script.py, and tests/unit/test_app_startup.py.

**Interface:** seed_demo_data flushes but does not commit. reset_demo_data owns one with session.begin transaction containing scoped delete and reseed work, so a hashing or insert failure rolls back every deletion.

- [ ] Add a rollback regression test that forces hash_password to raise during reseeding and verifies the original demo users, tickets, and audit rows remain.
- [ ] Run it to see the current intermediate commit fail the test.
- [ ] Remove the seed commit and move all reset queries/deletes plus the seed_demo_data(session) call inside one transaction. Keep unrelated records outside all predicates; have startup/script close the session only after success.
- [ ] Run seed/startup/reset tests and commit.

~~~text
python -m pytest tests/unit/test_seed.py tests/unit/test_reset_demo_script.py tests/unit/test_app_startup.py -q
git add app/services/seed.py app/main.py scripts/reset_demo.py tests
git commit -m "fix: make demo reset transactional"
~~~

### Task 6: Replace ad-hoc schema changes with Alembic

**Files:** Create alembic.ini, migrations/env.py, migrations/script.py.mako, and migrations/versions/20260827_add_ticket_service_area.py. Modify pyproject.toml, Dockerfile, app/database.py, tests/unit/test_ticket_service_area.py, and tests/unit/test_app_startup.py. Add tests/unit/test_migrations.py.

**Interfaces:** The revision adds/removes tickets.service_area as VARCHAR(48), non-null with identity_access server default, the service-area check constraint, and ix_tickets_service_area on SQLite and MySQL-compatible engines. create_schema creates missing tables then upgrades head on the exact engine connection; ensure_ticket_service_area delegates to the same path.

- [ ] Add failing tests for fresh SQLite startup, a legacy SQLite tickets table lacking service_area, default/nullability/check/index inspection, and downgrade. Skip the MySQL test only when MYSQL_TEST_DATABASE_URL is unset.
- [ ] Run the tests and confirm failure.
- [ ] Add the Alembic dependency and online env that uses config.attributes["connection"] when supplied, otherwise the configured engine, with target_metadata = Base.metadata.
- [ ] Implement an idempotent revision using inspect(bind); use op.batch_alter_table(..., recreate="always") for SQLite and op.add_column/op.drop_column plus explicit constraints/indexes for MySQL. Ensure upgrade repairs a pre-existing column's default, constraint, and index.
- [ ] Make create_schema call Base.metadata.create_all only for missing tables, then command.upgrade(..., "head"), and copy alembic.ini plus migrations into the Docker runtime image. Keep ensure_ticket_service_area as a compatibility wrapper.
- [ ] Run migration/database/packaging tests and commit.

~~~text
python -m pytest tests/unit/test_migrations.py tests/unit/test_ticket_service_area.py tests/database -q
git add alembic.ini migrations pyproject.toml Dockerfile app/database.py tests
git commit -m "feat: version ticket schema migrations"
~~~

### Task 7: Remove the UI test socket race

**Files:** Modify tests/conftest.py and tests/ui_playwright/test_agent_workflow.py.

**Interface:** The selected socket remains bound until Uvicorn takes ownership; uvicorn.Server.run receives sockets=[port_socket], and the fixture closes the socket only after server shutdown and thread join.

- [ ] Add a fixture smoke assertion that starts the live server repeatedly and reaches /api/health.
- [ ] Run the focused UI test once, then replace the with socket block with an explicitly closed-after-shutdown socket and pass it through server.run(sockets=[port_socket]).
- [ ] Run the UI smoke test and commit.

~~~text
python -m pytest tests/ui_playwright/test_agent_workflow.py -m ui -q
git add tests/conftest.py tests/ui_playwright/test_agent_workflow.py
git commit -m "test: keep dynamic UI server socket bound"
~~~

### Task 8: Humanize and align templates, assets, and documentation

**Files:** Modify all app/templates HTML files, docs/ui-design-system.md, README.md, docs/architecture.md, docs/demo-script.md, docs/test-strategy.md, docs/coverage-matrix.md, k8s/README.md, postman/README.md, performance/README.md, tests/api/test_web_pages.py, tests/assets/test_api_performance_assets.py, and tests/assets/test_recruiter_docs.py. Modify performance/qafusion-baseline.jmx to use valid zero-argument UUID generation with a per-iteration search marker.

**Interface:** User-visible copy uses Northstar Internal Services, request(s), Business impact, Requester, Owner, and Update request. Technical tickets/priority/QAFusion file and email namespaces remain only where needed for compatibility and are explained.

- [ ] Add failing copy/asset tests for no data-ws-token or token query URL, authoritative design-system labels, Northstar/request headings, Northstar health text, unique JMeter result directories, and valid per-iteration JMeter UUID marker data flow.
- [ ] Run focused tests and confirm failure.
- [ ] Remove QA-meta helper copy that does not help a user, use actionable labels such as Create a support request, Title, Description, Business impact, and Update request, and make the design-system document authoritative. Explain priority-to-Business-impact mapping in README/Postman.
- [ ] Update performance instructions to create performance/results/run-$(Get-Date -Format yyyyMMdd-HHmmss) (or an equivalent unique directory on Unix) and write JTL and HTML beneath it. Use JMeter's zero-argument ${__UUID()} function in a per-iteration marker initializer and reuse ${search_marker} for create/search correlation.
- [ ] Run page/asset tests and commit.

~~~text
python -m pytest tests/api/test_web_pages.py tests/assets -q
git add app/templates docs README.md k8s/README.md postman performance tests
git commit -m "docs: align Northstar product language"
~~~

### Task 9: Full verification and review handoff

**Files:** No new source files; inspect the complete branch and generated artifacts.

- [ ] Run Ruff and the complete non-UI suite.
~~~text
ruff check .
python -m pytest tests/api tests/contract tests/database tests/unit tests/websocket tests/assets --alluredir=allure-results
~~~
- [ ] Run the Playwright suite with the configured browser and inspect failures/screenshots rather than weakening assertions.
- [ ] Build the wheel and Docker image when available; validate Alembic upgrade head on SQLite and run the optional MySQL migration test when MYSQL_TEST_DATABASE_URL is configured.
- [ ] Re-run CodeRabbit from Ubuntu WSL on current HEAD without the unrelated no-merge-base base commit; verify the corrected JMeter UUID and marker data flow if it reappears.
- [ ] Record test commands/results, leave the branch unpushed, and provide the user a concise summary of fixes and environment-limited checks.

## Self-review checklist

- Spec coverage: Tasks 1–2 cover secrets/authentication; Task 4 covers cookie/origin WebSockets, cleanup, timeout, and reconnects; Tasks 3, 5, and 6 cover TTL, atomic reset, and migrations; Task 7 covers the socket race; Task 8 covers JMeter/docs and all approved humanization; Task 9 covers full verification/re-review.
- Placeholder scan: every task has concrete paths, commands, close codes, and signatures; no step relies on an unspecified implementation or validation.
- Type consistency: Settings.secret_key is a validated str; DuplicateUserError is handled by API and HTML; create_schema(Engine) and ensure_ticket_service_area(Engine) share the migration path; WebSocket transport has no token parameter in any consumer.

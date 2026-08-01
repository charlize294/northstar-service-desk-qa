# QAFusion Full Portfolio Project Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a self-contained Service Desk demo and recruiter-ready quality-engineering portfolio covering UI, API, OpenAPI contract, WebSocket, database, performance, legacy migration, CI, reporting, and free-tier deployment.

**Architecture:** A FastAPI modular monolith serves a responsive server-rendered web UI, REST API, OpenAPI schema, and WebSocket endpoint. SQLAlchemy selects SQLite for the free hosted profile and MySQL for Docker Compose; a cache/event abstraction selects in-process behavior or Redis. Python/pytest/Playwright is the primary automation stack, with compact Java Selenium and C# Playwright migration samples that exercise the same login behavior.

**Tech Stack:** Python 3.12+, FastAPI, SQLAlchemy, Jinja2, pytest, Playwright, Allure, MySQL, Redis, Postman/Newman, JMeter, Docker Compose, Java 21/Selenium/JUnit, .NET 9/Playwright/NUnit, GitHub Actions, GitLab CI, Kubernetes manifests.

---

## File map

- `app/main.py`: application factory and route registration.
- `app/config.py`: validated settings for test, Docker, and free-hosted profiles.
- `app/database.py`: engine/session lifecycle and schema creation.
- `app/models.py`: user, ticket, and audit-event persistence models.
- `app/schemas.py`: REST request and response contracts.
- `app/security.py`: password hashing and signed authentication tokens.
- `app/dependencies.py`: request-scoped database and current-user dependencies.
- `app/services/auth.py`: credential verification and seeded demo users.
- `app/services/tickets.py`: ticket authorization and lifecycle rules.
- `app/services/events.py`: in-process WebSocket fan-out.
- `app/api/*.py`: health, auth, ticket, and admin endpoints.
- `app/web/routes.py`: login, dashboard, ticket, and admin pages.
- `app/templates/*.html`: accessible recruiter-facing web pages.
- `app/static/styles.css`: responsive visual system.
- `app/static/app.js`: form enhancement and WebSocket updates.
- `tests/unit/`: configuration, security, and service behavior.
- `tests/api/`: API behavior and role authorization.
- `tests/contract/`: OpenAPI schema and response validation.
- `tests/websocket/`: real-time ticket events.
- `tests/database/`: direct persistence and audit checks.
- `tests/ui_playwright/`: page objects, desktop flows, and mobile smoke checks.
- `postman/`: collection, local environment, and Newman data.
- `performance/`: JMeter plan and execution guide.
- `migration-lab/selenium-java/`: one legacy Selenium/JUnit login smoke test.
- `migration-lab/playwright-csharp/`: one Playwright/NUnit login smoke test.
- `Dockerfile`, `docker-compose.yml`, `render.yaml`, `k8s/`: delivery profiles.
- `.github/workflows/ci.yml`, `.gitlab-ci.yml`: automated quality gates.
- `docs/*.md`, `README.md`: recruiter-facing evidence and instructions.

### Task 1: Python foundation and configuration

**Files:**
- Create: `pyproject.toml`
- Create: `.gitignore`
- Create: `.env.example`
- Create: `app/__init__.py`
- Create: `app/config.py`
- Test: `tests/unit/test_config.py`

- [ ] **Step 1: Write the failing settings tests**

```python
from app.config import Settings


def test_demo_profile_uses_sqlite_and_memory_events():
    settings = Settings(app_env="demo", secret_key="test-secret")
    assert settings.database_url.startswith("sqlite:///")
    assert settings.redis_url is None


def test_docker_profile_accepts_mysql_and_redis():
    settings = Settings(
        app_env="docker",
        secret_key="test-secret",
        database_url="mysql+pymysql://qafusion:qafusion@db/qafusion",
        redis_url="redis://redis:6379/0",
    )
    assert settings.database_url.startswith("mysql+pymysql://")
    assert settings.redis_url == "redis://redis:6379/0"
```

- [ ] **Step 2: Run the focused test and confirm the import failure**

Run: `python -m pytest tests/unit/test_config.py -q`  
Expected: collection fails with `ModuleNotFoundError: No module named 'app.config'`.

- [ ] **Step 3: Add packaging, dependencies, ignores, safe environment example, and a `pydantic-settings` `Settings` class with demo defaults**

```python
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    app_name: str = "QAFusion Service Desk"
    app_env: str = "demo"
    secret_key: str = "change-me-in-real-environments"
    database_url: str = "sqlite:///./qafusion-demo.db"
    redis_url: str | None = None
    demo_data_reset_on_start: bool = True


@lru_cache
def get_settings() -> Settings:
    return Settings()
```

- [ ] **Step 4: Install the editable project with test extras and run the test**

Run: `python -m pip install -e ".[test]" && python -m pytest tests/unit/test_config.py -q`  
Expected: `2 passed`.

- [ ] **Step 5: Commit the foundation**

Run: `git add pyproject.toml .gitignore .env.example app tests/unit/test_config.py && git commit -m "build: scaffold Python service"`.

### Task 2: Persistence models and seeded demo data

**Files:**
- Create: `app/database.py`
- Create: `app/models.py`
- Create: `app/services/__init__.py`
- Create: `app/services/seed.py`
- Test: `tests/unit/test_seed.py`

- [ ] **Step 1: Write a failing seed-data test that creates admin, agent, and customer users exactly once**

```python
def test_seed_demo_users_is_idempotent(session):
    seed_demo_users(session)
    seed_demo_users(session)
    roles = sorted(session.scalars(select(User.role)).all())
    assert roles == ["admin", "agent", "customer"]
```

- [ ] **Step 2: Run `python -m pytest tests/unit/test_seed.py -q` and confirm missing model/service imports**

- [ ] **Step 3: Implement SQLAlchemy models for `User`, `Ticket`, and `AuditEvent`, an engine/session factory, and idempotent fictional accounts**

```python
DEMO_USERS = (
    ("admin@qafusion.demo", "Admin Demo", "admin"),
    ("agent@qafusion.demo", "Agent Demo", "agent"),
    ("customer@qafusion.demo", "Customer Demo", "customer"),
)
```

Ticket statuses are constrained to `open`, `in_progress`, and `resolved`; priorities are `low`, `medium`, and `high`. Every state-changing ticket action writes an `AuditEvent` row.

- [ ] **Step 4: Run `python -m pytest tests/unit/test_seed.py -q`**

Expected: the idempotency test passes against an isolated SQLite database.

- [ ] **Step 5: Commit persistence**

Run: `git add app/database.py app/models.py app/services tests && git commit -m "feat: add service desk persistence"`.

### Task 3: Authentication and authorization

**Files:**
- Create: `app/security.py`
- Create: `app/services/auth.py`
- Create: `app/dependencies.py`
- Test: `tests/unit/test_security.py`
- Test: `tests/unit/test_auth_service.py`

- [ ] **Step 1: Write failing tests for password verification, expiring signed tokens, and invalid credentials**

```python
def test_password_round_trip():
    encoded = hash_password("Demo123!")
    assert encoded != "Demo123!"
    assert verify_password("Demo123!", encoded)
    assert not verify_password("wrong", encoded)


def test_signed_token_round_trip():
    token = create_access_token(7, "agent", "secret")
    assert read_access_token(token, "secret") == {"sub": 7, "role": "agent"}
```

- [ ] **Step 2: Run both focused modules and confirm missing security functions**

- [ ] **Step 3: Implement `hashlib.scrypt` password storage, HMAC-signed timed tokens, authentication service, and role guards**

The stored form is `scrypt$<salt-hex>$<digest-hex>`. Token payloads contain numeric `sub`, `role`, and expiry; malformed, expired, or incorrectly signed tokens raise one `AuthenticationError` type.

- [ ] **Step 4: Run `python -m pytest tests/unit/test_security.py tests/unit/test_auth_service.py -q`**

Expected: all security and auth-service tests pass.

- [ ] **Step 5: Commit authentication**

Run: `git add app tests/unit && git commit -m "feat: add signed authentication and roles"`.

### Task 4: REST API and OpenAPI contracts

**Files:**
- Create: `app/schemas.py`
- Create: `app/services/tickets.py`
- Create: `app/api/__init__.py`
- Create: `app/api/health.py`
- Create: `app/api/auth.py`
- Create: `app/api/tickets.py`
- Create: `app/api/admin.py`
- Create: `app/main.py`
- Create: `tests/conftest.py`
- Test: `tests/api/test_auth_api.py`
- Test: `tests/api/test_ticket_api.py`
- Test: `tests/api/test_authorization_api.py`
- Test: `tests/contract/test_openapi_contract.py`

- [ ] **Step 1: Write API tests for token issuance, customer ticket creation, agent assignment/status updates, and forbidden admin access**

```python
def test_customer_cannot_create_users(client, customer_headers):
    response = client.post(
        "/api/admin/users",
        headers=customer_headers,
        json={"email": "blocked@qafusion.demo", "name": "Blocked", "role": "agent", "password": "Demo123!"},
    )
    assert response.status_code == 403
    assert response.json()["detail"] == "Administrator role required"
```

- [ ] **Step 2: Run `python -m pytest tests/api tests/contract -q` and confirm route failures**

- [ ] **Step 3: Implement versioned `/api` routes and Pydantic contracts**

The API exposes `/api/health`, `/api/auth/token`, `/api/tickets`, `/api/tickets/{ticket_id}`, `/api/tickets/{ticket_id}/assign`, and `/api/admin/users`. Create operations return `201`; malformed requests return `422`; unauthenticated requests return `401`; role violations return `403`; missing records return `404`.

- [ ] **Step 4: Add a contract test that loads `/openapi.json`, validates required routes/security schemes, and validates a ticket response with `jsonschema`**

- [ ] **Step 5: Run `python -m pytest tests/api tests/contract -q`**

Expected: all REST and contract tests pass.

- [ ] **Step 6: Commit the API**

Run: `git add app tests && git commit -m "feat: add service desk REST API"`.

### Task 5: WebSocket events and database audit verification

**Files:**
- Create: `app/services/events.py`
- Create: `app/api/websocket.py`
- Test: `tests/websocket/test_ticket_events.py`
- Test: `tests/database/test_ticket_audit.py`

- [ ] **Step 1: Write failing tests for authenticated subscription, ticket-update broadcast, invalid token rejection, and audit-event persistence**

```python
def test_ticket_update_is_broadcast(client, agent_token, agent_headers, seeded_ticket):
    with client.websocket_connect(f"/ws/tickets?token={agent_token}") as socket:
        response = client.patch(
            f"/api/tickets/{seeded_ticket.id}",
            headers=agent_headers,
            json={"status": "in_progress"},
        )
        assert response.status_code == 200
        assert socket.receive_json()["event"] == "ticket.updated"
```

- [ ] **Step 2: Run both modules and confirm the missing WebSocket route/event service**

- [ ] **Step 3: Implement a lock-protected in-process connection manager and publish after successful commits**

Every payload contains `event`, `ticket_id`, `status`, `updated_by`, and ISO-8601 `occurred_at`. Invalid WebSocket tokens close with code `4401`.

- [ ] **Step 4: Verify event and audit tests pass**

Run: `python -m pytest tests/websocket tests/database -q`  
Expected: all tests pass and no event is emitted for a rolled-back update.

- [ ] **Step 5: Commit real-time behavior**

Run: `git add app tests && git commit -m "feat: broadcast audited ticket updates"`.

### Task 6: Responsive web application

**Files:**
- Create: `app/web/__init__.py`
- Create: `app/web/routes.py`
- Create: `app/templates/base.html`
- Create: `app/templates/login.html`
- Create: `app/templates/dashboard.html`
- Create: `app/templates/ticket_form.html`
- Create: `app/templates/ticket_detail.html`
- Create: `app/templates/admin_users.html`
- Create: `app/static/styles.css`
- Create: `app/static/app.js`
- Test: `tests/api/test_web_pages.py`

- [ ] **Step 1: Write failing page tests for accessible login labels, authenticated dashboard, role-aware navigation, and mobile viewport metadata**

- [ ] **Step 2: Run `python -m pytest tests/api/test_web_pages.py -q` and confirm missing page routes**

- [ ] **Step 3: Implement cookie-backed page authentication and focused templates**

The visual system uses navy/ink surfaces, mint status accents, warm white backgrounds, large readable typography, clear focus rings, a responsive sidebar, semantic tables, and empty/error states. The UI includes recruiter demo credentials without exposing real personal data.

- [ ] **Step 4: Add JavaScript that connects to `/ws/tickets`, updates matching status chips, announces changes through an `aria-live` region, and reconnects with bounded backoff**

- [ ] **Step 5: Run page and API regression tests**

Run: `python -m pytest tests/api tests/unit -q`  
Expected: all tests pass.

- [ ] **Step 6: Commit the web UI**

Run: `git add app tests && git commit -m "feat: add responsive service desk UI"`.

### Task 7: Playwright UI automation

**Files:**
- Create: `tests/ui_playwright/pages/login_page.py`
- Create: `tests/ui_playwright/pages/dashboard_page.py`
- Create: `tests/ui_playwright/pages/ticket_page.py`
- Create: `tests/ui_playwright/test_customer_ticket_flow.py`
- Create: `tests/ui_playwright/test_agent_workflow.py`
- Create: `tests/ui_playwright/test_mobile_smoke.py`
- Create: `tests/ui_playwright/test_accessibility_smoke.py`

- [ ] **Step 1: Write page-object tests that use accessible roles and labels, never arbitrary sleeps**

```python
def test_customer_can_create_ticket(page, live_server_url):
    login = LoginPage(page, live_server_url)
    login.open()
    login.sign_in("customer@qafusion.demo", "Demo123!")
    ticket = DashboardPage(page).create_ticket("Printer offline", "Floor 4 printer is unavailable", "high")
    expect(ticket.status).to_have_text("Open")
```

- [ ] **Step 2: Run one UI test before browser installation and confirm the environment requirement is reported clearly**

- [ ] **Step 3: Implement fixtures that start the test server on an available port, seed isolated data, capture trace/video/screenshot artifacts, and expose desktop/mobile projects**

- [ ] **Step 4: Install Chromium and run the UI suite**

Run: `python -m playwright install chromium && python -m pytest tests/ui_playwright -q`  
Expected: customer, agent, mobile, and accessibility smoke modules pass.

- [ ] **Step 5: Commit UI automation**

Run: `git add tests pyproject.toml && git commit -m "test: add Playwright UI automation"`.

### Task 8: Docker, MySQL, Redis, and free-hosted profile

**Files:**
- Create: `app/services/cache.py`
- Create: `tests/unit/test_cache.py`
- Create: `Dockerfile`
- Create: `docker-compose.yml`
- Create: `.dockerignore`
- Create: `scripts/reset_demo.py`
- Create: `render.yaml`

- [ ] **Step 1: Write failing cache tests for JSON round-trip, ticket-list invalidation, and safe no-Redis fallback**

- [ ] **Step 2: Implement `MemoryCache` and `RedisCache` behind the same async interface**

- [ ] **Step 3: Add a multi-stage Dockerfile and Compose services for app, MySQL 8, and Redis 7 with health checks**

The app service waits for healthy dependencies, receives secrets through environment variables, exposes port `8000`, and never embeds production credentials in the image.

- [ ] **Step 4: Add a free-tier `render.yaml` for one Docker service using `APP_ENV=demo`, an ephemeral SQLite file under `/tmp`, generated `SECRET_KEY`, and `/api/health`**

- [ ] **Step 5: Run local non-Docker tests and validate configuration text**

Run: `python -m pytest tests/unit/test_cache.py tests/unit/test_config.py -q`  
Expected: all cache/profile tests pass. If Docker is installed, also run `docker compose config` and `docker compose up --build --wait`.

- [ ] **Step 6: Commit delivery profiles**

Run: `git add app tests Dockerfile docker-compose.yml .dockerignore scripts render.yaml && git commit -m "ops: add container and free-tier profiles"`.

### Task 9: Postman, Newman, and JMeter assets

**Files:**
- Create: `postman/QAFusion.postman_collection.json`
- Create: `postman/local.postman_environment.json`
- Create: `postman/README.md`
- Create: `performance/qafusion-baseline.jmx`
- Create: `performance/README.md`

- [ ] **Step 1: Create a Postman collection with auth, create ticket, assign ticket, update status, list/filter, invalid auth, forbidden admin, and WebSocket request examples**

Collection tests assert status codes, JSON schema fields, response time below a documented local threshold, and pass the generated ticket ID between requests. Environment files contain only demo values.

- [ ] **Step 2: Validate collection JSON and run Newman when Node dependencies are installed**

Run: `npx newman run postman/QAFusion.postman_collection.json -e postman/local.postman_environment.json`  
Expected: all REST requests and collection assertions pass against a running demo app.

- [ ] **Step 3: Create a JMeter plan for token acquisition, concurrent ticket creation, and filtered ticket search**

The baseline uses 10 users, 10-second ramp-up, two loops, response assertions, JSON extractors, and HTML report output. It is explicitly a portfolio baseline rather than a capacity claim.

- [ ] **Step 4: Commit API/performance artifacts**

Run: `git add postman performance && git commit -m "test: add Postman and JMeter suites"`.

### Task 10: Legacy-to-modern migration lab

**Files:**
- Create: `migration-lab/selenium-java/pom.xml`
- Create: `migration-lab/selenium-java/src/test/java/demo/LoginSmokeTest.java`
- Create: `migration-lab/playwright-csharp/QAFusion.Playwright.csproj`
- Create: `migration-lab/playwright-csharp/LoginSmokeTests.cs`
- Create: `migration-lab/README.md`

- [ ] **Step 1: Add one Java Selenium/JUnit login smoke test using Selenium Manager and explicit waits**

- [ ] **Step 2: Add the same login behavior in C# Playwright/NUnit using semantic locators and automatic waiting**

- [ ] **Step 3: Document setup, identical acceptance criteria, code-size/reliability differences, and why Python Playwright remains the primary suite**

- [ ] **Step 4: Compile available migration samples**

Run: `dotnet test migration-lab/playwright-csharp/QAFusion.Playwright.csproj --no-restore` after restore.  
Run: `mvn -f migration-lab/selenium-java/pom.xml test` where Maven is installed.  
Expected: both samples compile; browser execution passes against a running app.

- [ ] **Step 5: Commit the migration lab**

Run: `git add migration-lab && git commit -m "test: compare legacy and modern UI automation"`.

### Task 11: CI, Allure, GitLab, and Kubernetes artifacts

**Files:**
- Create: `.github/workflows/ci.yml`
- Create: `.gitlab-ci.yml`
- Create: `k8s/configmap.yaml`
- Create: `k8s/deployment.yaml`
- Create: `k8s/service.yaml`
- Create: `k8s/README.md`

- [ ] **Step 1: Add GitHub jobs for Python checks, API/contract/WebSocket/database tests, Playwright UI tests, Newman, and optional migration-lab compilation**

Jobs use service containers only where needed, cache dependencies, publish Allure/Playwright artifacts on every outcome, and contain no stored secrets.

- [ ] **Step 2: Add a GitLab pipeline with equivalent `quality`, `api`, `ui`, and `report` stages**

- [ ] **Step 3: Add non-production Kubernetes manifests with probes, non-root security context, resource requests/limits, and ConfigMap-only safe values**

- [ ] **Step 4: Parse YAML files and run all locally available test jobs**

Expected: workflow/config syntax is valid; unsupported Docker/Kubernetes commands are documented as environment limitations rather than silently skipped.

- [ ] **Step 5: Commit CI and deployment artifacts**

Run: `git add .github .gitlab-ci.yml k8s && git commit -m "ci: add portable quality pipelines"`.

### Task 12: Recruiter documentation and final verification

**Files:**
- Create: `README.md`
- Create: `docs/architecture.md`
- Create: `docs/test-strategy.md`
- Create: `docs/coverage-matrix.md`
- Create: `docs/sample-defects.md`
- Create: `docs/demo-script.md`
- Create: `LICENSE`

- [ ] **Step 1: Write a README that presents value within the first screen**

It includes project outcome, live-demo/API-doc/report placeholders expressed as environment-neutral URL patterns, architecture, demo credentials, quick start, test commands, CI badges, artifact screenshots to add after first public run, free-tier limitations, and a privacy statement.

- [ ] **Step 2: Write architecture, risk-based strategy, requirement-to-test coverage matrix, three fictional bug reports, and a 90-second recording script**

- [ ] **Step 3: Run placeholder, secret, and consistency scans**

Run: `rg -n "(company-secret|real-customer|BEGIN PRIVATE KEY)" .`  
Expected: no matches. Confirm every command and path in the README exists.

- [ ] **Step 4: Run the complete locally supported verification suite**

Run: `python -m pytest tests/unit tests/api tests/contract tests/websocket tests/database -q`  
Run: `python -m pytest tests/ui_playwright -q` after Chromium installation.  
Run: `dotnet build migration-lab/playwright-csharp/QAFusion.Playwright.csproj`.  
Expected: all locally supported checks pass; Docker/Maven/JMeter execution is separately identified when those binaries are unavailable.

- [ ] **Step 5: Review the diff and commit the recruiter package**

Run: `git status --short && git diff --check && git add README.md docs LICENSE && git commit -m "docs: finish recruiter-facing portfolio"`.

### Task 13: Public launch after explicit authorization

**Files:**
- Modify: `README.md`
- Modify: `render.yaml` only if the selected free provider requires a provider-specific adjustment.

- [ ] **Step 1: Confirm the user's GitHub repository name, public visibility, and free hosting provider account**

- [ ] **Step 2: Push the local `main` branch only after explicit external-publishing approval**

- [ ] **Step 3: Create the free-tier web service, verify `/`, `/docs`, `/api/health`, and WebSocket behavior, then replace URL patterns in README with the real links**

- [ ] **Step 4: Verify no billing-enabled resources or paid custom domains were created**

- [ ] **Step 5: Run one smoke test against the public URL and commit only the final documentation links**

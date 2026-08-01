# QAFusion Service Desk: Portfolio Design

**Status:** Proposed for review  
**Purpose:** A single, public, self-contained quality-engineering portfolio project for job applications.

## 1. Product concept

QAFusion is a small, containerized Service Desk application and its complete quality-engineering harness. The application is deliberately a test target rather than a production product: customers create support tickets, agents assign and resolve them, and administrators manage users. Ticket changes appear in the web UI and are broadcast to connected clients in real time.

The repository tells one coherent story: an existing Selenium-based smoke suite is being modernized into a reliable Playwright and API-first test platform, supported by contract, WebSocket, database, performance, reporting, and CI checks.

## 2. Recruiter-facing outcome

A reviewer should be able to clone the repository, start the test target with Docker Compose, run the core automated suite, and inspect a published or locally generated Allure report. The README will lead with a short architecture diagram, a 1–2 minute demo recording, commands, and evidence of CI results.

No employer code, credentials, customer data, or proprietary test cases will be included.

## 3. Test target scope

### User roles

- **Customer:** registers, signs in, creates and views own tickets.
- **Agent:** views an assigned queue, updates priority/status, and resolves tickets.
- **Administrator:** creates users and assigns tickets.

### Core workflows

1. Authenticate a customer and create a ticket with validated fields.
2. Assign the ticket to an agent through the UI or REST API.
3. Update its status from `Open` to `In Progress` to `Resolved`.
4. Confirm another connected user receives the update through WebSocket notification.
5. Confirm that an unauthorized role cannot access administration actions.
6. Search and filter the ticket list.

The app will expose an OpenAPI document for its REST endpoints. It will persist data in MySQL and use Redis for cache or event/session support when running under Docker. A lightweight local-development fallback may be used only where it keeps the core test suite runnable without Docker.

## 4. Automation design

### Primary, runnable stack

- **Python, pytest, Playwright:** reliable UI smoke and regression coverage, traces/screenshots/video on failures.
- **Python API tests:** authentication, ticket lifecycle, error handling, and data setup/cleanup.
- **Postman collection + Newman:** a portable API collection with environment-specific variables.
- **OpenAPI contract tests:** request/response validation against the exposed schema.
- **Python WebSocket tests:** live status-notification behavior and invalid subscription scenarios.
- **SQL assertions:** targeted verification of ticket persistence and audit state; tests must not rely on the database for ordinary UI assertions.
- **JMeter:** a small baseline plan for concurrent ticket creation and ticket search.

### Legacy-to-modernization evidence

The main suite remains Python/Playwright; it is not diluted by full duplicate suites in several languages. A compact `legacy-selenium` module will contain only two critical UI smoke scenarios implemented in the older Selenium style, with a short comparison explaining the migration to Playwright. This makes the Java/C#/Selenium background relevant without pretending that a new system should be built around legacy tooling.

The particular legacy language will be selected for easiest reproducible execution and stated clearly in the README. JavaScript is used only inside the UI where necessary for dynamic behavior; it is not a separate automation framework.

## 5. Repository layout

```text
qafusion-service-desk/
  app/                         # minimal Service Desk test target
  tests/
    ui_playwright/              # primary Python UI suites and page objects
    api/                        # Python service tests
    contract/                   # OpenAPI validation
    websocket/                  # real-time notification tests
    database/                   # narrowly scoped SQL checks
    legacy_selenium/            # two legacy smoke scenarios only
  postman/                      # collection and safe example environments
  performance/                  # JMeter plan and README
  docker-compose.yml
  k8s/                          # optional deployment manifests, not required for local use
  .github/workflows/
  .gitlab-ci.yml                # CI equivalent, documented but secondary
  docs/
    architecture.md
    test-strategy.md
    coverage-matrix.md
    sample-defects.md
    superpowers/specs/
  README.md
```

## 6. CI, reporting, and reliability

GitHub Actions is the primary visible pipeline because the project will be hosted publicly on GitHub. It will:

1. Start the test target or test against the Compose service.
2. Run API/contract/WebSocket tests before UI tests.
3. Run UI smoke tests on pull requests and the broader regression set on a scheduled/manual workflow.
4. Upload Allure results, Playwright traces, screenshots, videos, and relevant logs as artifacts.
5. Fail predictably when a test target or assertion fails; retries are limited to clearly identified transient browser/network setup failures, never business assertions.

The repository will include a GitLab CI equivalent to demonstrate portability, but only GitHub Actions is required to pass for the portfolio.

## 7. Free-tier deployment profile

The public recruiter demo must be deployable on a free hosting tier and must not require a paid custom domain. It will run as one Docker web service on the provider's free subdomain. The hosted profile uses SQLite and an in-process WebSocket event broker so that it does not require separately billed MySQL or Redis services. Demo data is fictional, seeded automatically, and reset on application restart or through a protected scheduled maintenance command.

The production-like local and CI profiles continue to demonstrate MySQL and Redis integration through Docker Compose. The README must make the profile difference explicit. Cold starts, sleeping instances, provider quotas, and policy changes are accepted limitations of free-tier hosting. Kubernetes manifests remain portfolio artifacts and are not deployed to a paid cluster.

## 8. Documentation and manual-quality artifacts

- Risk-based test strategy and test pyramid rationale.
- Requirements-to-test coverage matrix for the six core workflows.
- Three fictional, reproducible bug reports with expected/actual result and severity rationale.
- Test-data approach, environment configuration rules, and secrets policy.
- Accessibility/mobile compatibility smoke-check rationale; Playwright device emulation covers a representative mobile viewport.

## 9. Explicit non-goals

- No real payment processing, customer integrations, or production hosting.
- No attempt to recreate Jira, Kubernetes operations, Oracle, SAP BOE, or Crystal Reports in full.
- No large duplicate test suites simply to list every prior language or tool.
- No secrets committed to source control. Safe `.env.example` files only.

## 10. Definition of done

The portfolio is ready to share when all of the following are true:

- A new user can start the app and execute the core Python suite from documented commands.
- UI, API, OpenAPI, WebSocket, database, and performance examples are present and explained.
- At least the core happy path and meaningful negative/authorization cases run in CI.
- Failure artifacts and a readable Allure report are available.
- README, architecture, test strategy, coverage matrix, and safe setup instructions are complete.
- All content is fictional and independently authored.
- A provider-neutral Docker deployment configuration supports a public free-tier demo without requiring a custom domain or paid backing service.

## 11. Delivery sequence

1. Scaffold the test target, API specification, and Docker environment.
2. Implement seed data and core REST/WebSocket workflows.
3. Add API, contract, and WebSocket automation.
4. Add Playwright UI automation and a compact legacy comparison suite.
5. Add DB checks, JMeter example, Allure reporting, and CI.
6. Finish recruiter-facing documentation, demo instructions, and verification.

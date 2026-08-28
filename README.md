# Northstar Internal Services — QA Automation Portfolio

[![CI](https://github.com/charlize294/northstar-service-desk-qa/actions/workflows/ci.yml/badge.svg)](https://github.com/charlize294/northstar-service-desk-qa/actions/workflows/ci.yml)
[![Allure Report](https://img.shields.io/badge/Allure_Report-view_public_report-ff2a6d)](https://charlize294.github.io/northstar-service-desk-qa/)

**Northstar Internal Services is a fictional product:** an intentionally small internal service-desk test target paired with an executable QA automation portfolio, not a production help desk. It demonstrates role-aware request handling, categorized service areas, API and WebSocket checks, browser and accessibility coverage, performance baselines, and CI artifact definitions a reviewer can inspect.

**Primary stack:** Python, pytest + Playwright; FastAPI, OpenAPI, and WebSocket; SQL; Postman/Newman; JMeter; Docker, Redis, and MySQL; GitHub Actions, Allure, and Kubernetes; plus a Java Selenium / C# Playwright migration lab. Start with the [architecture](docs/architecture.md), then use the [quick evidence](#quick-evidence) and [coverage matrix](docs/coverage-matrix.md) to trace each claim to an executable asset.

> [!NOTE]
> All names, requests, credentials, defect examples, and data in this repository are fictional portfolio material. No employer, customer, or production data is included. Northstar Internal Services is the only product name. The legacy `QAFusion` namespace remains only where compatibility requires it: file and package names, demo email addresses, session/cache/database/Render identifiers, and technical asset names. It is not a real organization or a second product.

## Recruiter quick evidence

| What to inspect | Evidence |
| --- | --- |
| Product behavior | Northstar request creation, service-area filtering, updates, and persisted activity in [`app/`](app/) |
| QA design | [risk-based test strategy](docs/test-strategy.md) and [coverage matrix](docs/coverage-matrix.md) |
| Executable automation | [`tests/`](tests/), [`postman/`](postman/), and [`performance/`](performance/) |
| CI evidence | [Public Allure report](https://charlize294.github.io/northstar-service-desk-qa/), [workflow](.github/workflows/ci.yml), coverage, browser evidence, and Newman HTML |
| Migration range | [Java Selenium and C# Playwright lab](migration-lab/README.md) |
| Recruiter walkthrough | [90-second demo script](docs/demo-script.md) and [fictional sample defects](docs/sample-defects.md) |

## Portfolio preview

These screenshots show the fictional test target exercised by the Playwright and API suites.

### Agent service queue

![Northstar agent service queue with status and service-area filters](docs/images/service-queue-desktop.png)

### Request details on desktop

![Northstar request details and update controls on desktop](docs/images/request-detail-desktop.png)

### Request details on mobile

![Northstar responsive request details on a mobile viewport](docs/images/request-detail-mobile.png)

## Demo roles (fictional local data)

| Role | Sign-in | Capability |
| --- | --- | --- |
| Customer | `customer@qafusion.demo` / `Demo123!` | Create and view own requests |
| Agent | `agent@qafusion.demo` / `Demo123!` | Work assigned requests and receive live update events |
| Administrator | `admin@qafusion.demo` / `Demo123!` | Assign requests and manage fictional users |

These are deliberately public, non-secret demo credentials for a disposable local database. Reset only this fictional data with `python -m scripts.reset_demo --yes`; do not use this repository or its reset command against a shared or production database.

Product copy uses **request**. The technical `ticket` namespace remains in routes, Python models, database tables, event names, and test/asset filenames to preserve the implemented API and storage contracts. Likewise, the JSON and database field `priority` maps directly to **Business impact** in the Northstar UI: low, medium, and high are the same values, not separate fields. Each request page also derives a deterministic **Demo target** from its creation time: high adds 4 hours, medium 8 hours, and low 16 hours. Those fixed values make screenshots and assertions understandable; they are not an SLA, response-time promise, or operational metric. The Activity timeline reads persisted `AuditEvent` records for creation, assignment, and updates rather than generating a fictional history in the browser.

## Quickstart

Prerequisite: Python 3.12. From the repository root in PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -e '.[test]'
Copy-Item .env.example .env
$secret = .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
(Get-Content .env) -replace '^SECRET_KEY=.*$', "SECRET_KEY=$secret" | Set-Content .env
.\.venv\Scripts\python.exe -m scripts.reset_demo --yes
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

The `.env` copy is required on a fresh clone because `SECRET_KEY` has no insecure default. The command above replaces the example placeholder with a random local key; never commit `.env` or reuse this key in a shared environment. On macOS/Linux, use `.venv/bin/python`, `cp .env.example .env`, and the equivalent shell assignment. Open `http://127.0.0.1:8000/` for the UI, `http://127.0.0.1:8000/docs` for OpenAPI, and `http://127.0.0.1:8000/api/health` for health. The local default is SQLite with an in-process cache fallback; set `REDIS_URL` only when testing Redis explicitly.

### Tests and browser evidence

In a second terminal, run non-UI tests:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/unit tests/assets tests/api tests/contract tests/websocket tests/database
```

Install Chromium in the project-local cache (rather than a global cache), then run the
[UI Playwright suite](tests/ui_playwright/):

```powershell
$env:PLAYWRIGHT_BROWSERS_PATH = (Join-Path (Get-Location) ".playwright-browsers")
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe -m pytest tests/ui_playwright -m ui
```

Playwright’s [browser-installation guidance](https://playwright.dev/python/docs/browsers) explains the browser download. Failure screenshots, videos, and traces are retained under `test-results/playwright`; CI uploads that directory and its Allure results as separate artifacts. Allure result files are written to `allure-results` when `--alluredir=allure-results` is supplied.

### API, performance, and containers

With the local server running, use the supported
[REST collection](postman/QAFusion.postman_collection.json) with the
[local Postman environment](postman/local.postman_environment.json):

```powershell
npx --yes newman@6 run postman/QAFusion.postman_collection.json -e postman/local.postman_environment.json --reporters cli
```

Newman 6 does **not** execute WebSocket requests; use the separate [`postman/QAFusion.websocket.postman_collection.json`](postman/QAFusion.websocket.postman_collection.json) in Postman desktop as documented in [`postman/README.md`](postman/README.md). For the local-only JMeter baseline, follow [`performance/README.md`](performance/README.md) and run the [existing plan](performance/qafusion-baseline.jmx), for example:

```powershell
$runTimestamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$runDirectory = "performance/results/run-$runTimestamp"
New-Item -ItemType Directory -Path $runDirectory | Out-Null
jmeter.bat -n -t performance/qafusion-baseline.jmx -Jprotocol=http -Jhost=127.0.0.1 -Jport=8000 -l "$runDirectory/qafusion.jtl" -e -o "$runDirectory/html"
```

JMeter and Java are external prerequisites; this is a light local baseline, not a capacity claim. [`docker-compose.yml`](docker-compose.yml) starts the app with Redis and MySQL for local integration exploration:

```powershell
docker compose --env-file .env up --build
```

Compose requires the `SECRET_KEY` supplied by the fresh-clone `.env` setup above and stops with an actionable error when it is absent. Docker is not required for the SQLite quickstart. Its other Compose defaults are local-only and must not be treated as production credentials.

## CI and reports

The [GitHub Actions workflow](.github/workflows/ci.yml) defines lint; unit/assets, API, contract, WebSocket, database, UI, and Newman lanes. When the workflow runs, its upload steps collect `allure-results`, `coverage.xml`, `test-results/playwright`, `newman/report.html`, and a consolidated `ci-evidence` artifact. The Java/.NET migration lane is manual because Maven and NuGet are external dependencies; it does not represent a locally verified build unless its workflow run is available for review.

## Deploy only after your own setup

This repository includes a free-profile Render blueprint in [`render.yaml`](render.yaml), but it is **not deployed by this repository**. A recruiter can inspect the source and docs, run it locally, or fork it and connect a user-owned GitHub repository and Render account. After Render creates the service, its URL pattern will be:

```text
https://<render-service>.onrender.com/
https://<render-service>.onrender.com/docs
https://<render-service>.onrender.com/api/health
```

The free profile can cold-start, stores SQLite only in ephemeral `/tmp`, and has no hosted external Redis or MySQL in this configuration. The deployer must own the GitHub/Render setup, review generated `SECRET_KEY` handling, and accept those demo-only limits before sharing an instance. See [architecture](docs/architecture.md) for the local Compose versus Render comparison and [`k8s/README.md`](k8s/README.md) for the non-production Kubernetes example.

## Contact

Charlize Jamila A. Paw — [LinkedIn](https://www.linkedin.com/in/charlizepaw/)

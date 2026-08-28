# Architecture

Northstar Internal Services is a deliberately narrow, fictional internal service-desk product. Its value is the traceable quality surface around implemented request paths: browser or API client, role authorization, SQL persistence, cache behavior, persisted activity, and WebSocket notification. It is not a real employer or customer system.

```mermaid
flowchart LR
    R["Recruiter / test runner"] --> UI["Server-rendered UI\napp/web + static assets"]
    R --> API["FastAPI REST + OpenAPI\n/api and /docs"]
    UI --> SVC["Auth and ticket services"]
    API --> SVC
    SVC --> DB[("SQLAlchemy persistence\nSQLite locally / MySQL in Compose")]
    DB --> TICKETS["Ticket rows\nservice_area + priority"]
    DB --> AUDIT["AuditEvent rows\nactivity timeline source"]
    API --> CACHE["Ticket-list cache\nRedis or in-process fallback"]
    SVC --> EVENTS["In-process ticket event publisher"]
    EVENTS --> WS["Authenticated WebSocket\n/ws/tickets"]
    WS --> UI
    CI["GitHub Actions"] --> TESTS["pytest, Playwright, Newman"]
    TESTS --> ART["Allure / coverage / screenshots\ntrace-video / Newman HTML"]
```

## Components and data flow

`app/main.py` wires FastAPI routes, templates, health, OpenAPI, and the WebSocket endpoint. The web pages and API share application services: authentication creates a role-bearing token, request operations enforce the caller's role, and SQLAlchemy persists users, requests, and audit data. The implementation retains `ticket` in route, model, table, event, and cache names as a technical compatibility namespace; Northstar Internal Services presents those records to users as requests.

Create, filter, and update flows use the same typed service-area values. Creation stores the persisted `Ticket.service_area`; API and server-rendered queue filters query that column; API updates can change it and record the change. `priority` remains the API, schema, and database field for compatibility and maps directly to **Business impact** in the Northstar UI using the same low/medium/high values. The detail page calculates a deterministic demo target from `created_at` plus 4 hours for high, 8 for medium, or 16 for low. That calculation is test data for a repeatable portfolio scenario, not an SLA or service-performance claim.

Creation, assignment, and changed fields are stored as `AuditEvent` rows. The request detail route queries those rows newest-first, loads their actors, and translates them into the Activity timeline; the browser does not invent activity entries. A ticket update also publishes a separate in-process event. Authenticated listeners on `/ws/tickets` receive that event and the UI exposes it through an accessible live region. The WebSocket fan-out is process-local and is not presented as a cross-instance message bus.

The API ticket-list cache key includes role, user, status, `priority`, `service_area`, and search. Create, update, and assignment API routes invalidate that namespace. The cache abstraction uses Redis when `REDIS_URL` is configured and reachable; otherwise, the local demo uses an in-process fallback, so a tester can run the portfolio with SQLite and no services installed. That fallback is convenient, not distributed-cache evidence.

## Local Compose and free Render profile

| Concern | Local Compose | Render free profile in `render.yaml` |
| --- | --- | --- |
| App | Docker image on port 8000 | Docker web service behind Render URL |
| Data | MySQL 8.4 volume | SQLite at `/tmp/qafusion-demo.db` |
| Cache | Redis 7 volume | In-process fallback; no hosted Redis configured |
| Reset | Compose demo reset-on-start default | Reset-on-start and ephemeral filesystem |
| Intended use | Local integration exploration | User-owned, disposable demonstration only |
| Limitations | Docker and local resources required | Cold starts; `/tmp` loss on restart; no external MySQL/Redis |

This repository has no evidenced live Render deployment or hostname. A user-owned GitHub repository and Render account must create the service; only then would the URL follow the placeholder pattern `https://<render-service>.onrender.com/` with `/docs` and `/api/health` paths.

## CI evidence and security boundaries

The workflow defines separate quality, API, UI, Newman, report, and optional migration-lab work. Its upload steps collect Allure result data, coverage XML, Playwright screenshots/videos/traces, Newman HTML, and a consolidated evidence artifact when those jobs run. Artifacts show what a particular workflow run exercised; they are not a production certification, uptime record, or availability promise.

Secrets stay out of source: `.env.example` contains only a replacement marker, local Compose defaults are explicitly local-only, and Render generates `SECRET_KEY`. Tokens and generated reports can contain runtime information, so they should not be committed or shared outside a controlled review. Future Redis/MySQL credentials belong in the target platform’s secret store, never in repository configuration or test fixtures.

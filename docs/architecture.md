# Architecture

QAFusion is a deliberately narrow, fictional Service Desk target. Its value is not feature count; it is the traceable quality surface around a real request path: browser or API client, role authorization, SQL persistence, cache behavior, and WebSocket notification.

```mermaid
flowchart LR
    R["Recruiter / test runner"] --> UI["Server-rendered UI\napp/web + static assets"]
    R --> API["FastAPI REST + OpenAPI\n/api and /docs"]
    UI --> SVC["Auth and ticket services"]
    API --> SVC
    SVC --> DB[("SQLite locally\nMySQL in Compose")]
    SVC --> CACHE["Redis in Compose\nor in-process fallback"]
    SVC --> EVENTS["Ticket event publisher"]
    EVENTS --> WS["Authenticated WebSocket\n/ws/tickets"]
    WS --> UI
    CI["GitHub Actions"] --> TESTS["pytest, Playwright, Newman"]
    TESTS --> ART["Allure / coverage / screenshots\ntrace-video / Newman HTML"]
```

## Components and data flow

`app/main.py` wires FastAPI routes, templates, health, OpenAPI, and the WebSocket endpoint. The web pages and API use the same application services: authentication creates a role-bearing token, ticket operations enforce that role, and SQLAlchemy persists users, tickets, and audit data. A ticket update publishes an event; authenticated listeners on `/ws/tickets` receive the change and the UI exposes it through an accessible live region.

The cache abstraction accepts Redis when `REDIS_URL` is configured. Without it, the local demo uses a safe in-process fallback, so a tester can run the portfolio with SQLite and no services installed. That fallback is convenient, not distributed-cache evidence.

## Local Compose and free Render profile

| Concern | Local Compose | Render free profile in `render.yaml` |
| --- | --- | --- |
| App | Docker image on port 8000 | Docker web service behind Render URL |
| Data | MySQL 8.4 volume | SQLite at `/tmp/qafusion-demo.db` |
| Cache | Redis 7 volume | In-process fallback; no hosted Redis configured |
| Reset | Compose demo reset-on-start default | Reset-on-start and ephemeral filesystem |
| Intended use | Local integration exploration | Shareable, disposable demonstration only |
| Limitations | Docker and local resources required | Cold starts; `/tmp` loss on restart; no external MySQL/Redis |

No live Render hostname is claimed here. A user-owned GitHub repository and Render account must create the service; the documented post-creation URL pattern is `https://<render-service>.onrender.com/` with `/docs` and `/api/health` paths.

## CI evidence and security boundaries

The workflow separates quality, API, UI, Newman, report, and optional migration-lab work. It uploads Allure result data, coverage XML, Playwright screenshots/videos/traces, Newman HTML, and a consolidated evidence artifact. Artifacts show what that workflow run exercised; they are not a production certification or availability promise.

Secrets stay out of source: `.env.example` contains only a replacement marker, local Compose defaults are explicitly local-only, and Render generates `SECRET_KEY`. Tokens and generated reports can contain runtime information, so they should not be committed or shared outside a controlled review. Future Redis/MySQL credentials belong in the target platform’s secret store, never in repository configuration or test fixtures.

# Coverage Matrix

This compact matrix maps the fictional Service Desk’s core workflows to executable evidence. “Planned/manual” is intentionally visible where a tool cannot run a protocol or external runtime is unavailable; it is not represented as a passing automated check.

| Workflow / quality risk | Automation layers | Primary tests or assets | Evidence / status |
| --- | --- | --- | --- |
| Customer signs in and creates a ticket | API, database, UI, Postman | `tests/api/test_auth_api.py`, `tests/api/test_ticket_api.py`, `tests/ui_playwright/test_customer_ticket_flow.py`, `postman/QAFusion.postman_collection.json` | Automated locally/CI; Newman HTML artifact |
| Administrator assigns a ticket | API, database, UI, Postman | `tests/api/test_authorization_api.py`, `tests/database`, `tests/ui_playwright/test_agent_workflow.py` | Automated; role boundary visible in API/UI results |
| Agent updates ticket status | API, database, UI, Postman | `tests/api/test_ticket_api.py`, `tests/database`, `tests/ui_playwright/test_agent_workflow.py` | Automated; chained collection evidence |
| Ticket search and filters work | API, UI, Postman, JMeter | `tests/api/test_ticket_api.py`, `tests/ui_playwright/test_agent_workflow.py`, `performance/qafusion-baseline.jmx` | Automated API/UI; JMeter is local baseline |
| Invalid login is rejected | Unit, API, Postman | `tests/unit/test_security.py`, `tests/api/test_auth_api.py`, Postman negative request | Automated; contract/status assertions |
| Customer cannot administer users | API, contract, Postman | `tests/api/test_authorization_api.py`, `tests/contract`, Postman forbidden request | Automated security evidence |
| WebSocket update reaches subscribed agent | WebSocket, UI, manual Postman | `tests/websocket`, UI live region, `postman/QAFusion.websocket.postman_collection.json` | Automated pytest; Postman is manual (Newman limitation) |
| Accessibility and mobile controls remain usable | UI accessibility, mobile | `tests/ui_playwright/test_accessibility_smoke.py`, `tests/ui_playwright/test_mobile_smoke.py` | Browser evidence: screenshot/video/trace on failure |
| Cache fallback and Redis boundary | Unit, API, Compose | `tests/unit/test_cache.py`, `docker-compose.yml` | Automated fallback; Redis integration requires local Compose |
| Free-hosted behavior is stated safely | Asset, health smoke, documentation | `render.yaml`, `tests/assets/test_recruiter_docs.py`, `/api/health` | Pre-deployment pattern only; cold start and `/tmp` limits disclosed |

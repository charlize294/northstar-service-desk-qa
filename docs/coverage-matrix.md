# Coverage Matrix

This compact matrix maps the fictional Northstar Internal Services product to executable repository evidence. Product language uses requests and Business impact; `ticket`, `priority`, and QAFusion in paths or asset names are retained technical compatibility namespaces. The matrix does not claim a live deployment, pass rate, coverage percentage, or production result. “Manual” is visible where the selected runner cannot execute a protocol; it is not represented as an automated check.

| Workflow / quality risk | Automation layers | Primary tests or assets | Evidence / status |
| --- | --- | --- | --- |
| Customer signs in and submits a request | API, database, UI, Postman | `tests/api/test_auth_api.py`, `tests/api/test_ticket_api.py`, `tests/ui_playwright/test_customer_ticket_flow.py`, `postman/QAFusion.postman_collection.json` | Executable request creation and chained API assertions |
| Service-area create, filter, and update | Unit, API, contract, UI, Postman | `tests/unit/test_ticket_service_area.py`, `tests/api/test_ticket_api.py`, `tests/contract/test_openapi_contract.py`, `tests/ui_playwright/test_customer_ticket_flow.py`, `tests/ui_playwright/test_agent_workflow.py`, `postman/QAFusion.postman_collection.json` | Persists a valid area; create/filter have API and UI evidence; update has API/audit evidence |
| Deterministic demo targets (4/8/16 hours) | Unit, server-rendered UI | `tests/unit/test_ticket_presentation.py`, `tests/api/test_web_pages.py`, `tests/ui_playwright/test_customer_ticket_flow.py` | Verifies the Business-impact-to-hours calculation and rendered Demo target; explicitly not an SLA |
| AuditEvent-sourced activity timeline | Unit, database, server-rendered UI | `tests/unit/test_ticket_presentation.py`, `tests/database/test_ticket_audit.py`, `tests/api/test_web_pages.py`, `tests/ui_playwright/test_customer_ticket_flow.py` | Verifies persisted creation/update events, actor loading, ordering, and visible Activity content |
| Administrator assigns a request | API, authorization, database, Postman | `tests/api/test_authorization_api.py`, `tests/api/test_ticket_api.py`, `postman/QAFusion.postman_collection.json` | Executable role boundary, response, and persisted assignee checks |
| Agent updates request status | API, database, UI, Postman | `tests/api/test_ticket_api.py`, `tests/database/test_ticket_audit.py`, `tests/ui_playwright/test_agent_workflow.py`, `postman/QAFusion.postman_collection.json` | Executable update, persisted audit, rendered status, and chained collection checks |
| Search and combined filters | API, UI, Postman, JMeter | `tests/api/test_ticket_api.py`, `tests/ui_playwright/test_agent_workflow.py`, `postman/QAFusion.postman_collection.json`, `performance/qafusion-baseline.jmx` | API/UI/Postman assertions; JMeter remains a local baseline only |
| Invalid login is rejected | Unit, API, Postman | `tests/unit/test_security.py`, `tests/api/test_auth_api.py`, `postman/QAFusion.postman_collection.json` | Executable status and generic-error assertions |
| Customer cannot administer users | API, contract, Postman | `tests/api/test_authorization_api.py`, `tests/contract/test_openapi_contract.py`, `postman/QAFusion.postman_collection.json` | Executable forbidden-response evidence |
| WebSocket update reaches a subscribed agent | WebSocket, UI, manual Postman | `tests/websocket/test_ticket_events.py`, UI live region in `app/static/app.js`, `postman/QAFusion.websocket.postman_collection.json` | pytest covers server events; Postman desktop step is manual because Newman 6 does not run WebSockets |
| Desktop and mobile Playwright behavior | UI accessibility, laptop layout, mobile overflow | `tests/ui_playwright/test_accessibility_smoke.py`, `tests/ui_playwright/test_agent_workflow.py`, `tests/ui_playwright/test_mobile_smoke.py` | Executable browser assertions; configured screenshot/video/trace retention applies on failure |
| Cache fallback and Redis boundary | Unit, API, Compose | `tests/unit/test_cache.py`, `tests/api/test_ticket_api.py`, `docker-compose.yml` | In-process fallback is directly tested; Redis exploration requires local Compose |
| Undeployed Render profile is stated safely | Asset, health route, documentation | `render.yaml`, `tests/assets/test_recruiter_docs.py`, `/api/health` | Placeholder URL pattern only; user-owned deployment and ephemeral `/tmp` limits disclosed |

## Focused execution

From the repository root after installing the test dependencies, these commands run the core non-browser and browser evidence named above:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/unit/test_ticket_service_area.py tests/unit/test_ticket_presentation.py tests/api/test_ticket_api.py tests/contract/test_openapi_contract.py tests/database/test_ticket_audit.py
.\.venv\Scripts\python.exe -m pytest tests/ui_playwright/test_customer_ticket_flow.py tests/ui_playwright/test_agent_workflow.py tests/ui_playwright/test_accessibility_smoke.py tests/ui_playwright/test_mobile_smoke.py -m ui
```

The Playwright command requires the project-local browser installation described in the root README. A command is evidence only for the run that produced its output; this matrix does not substitute for that output.

# 90-Second Demo Script

Use only the fictional `@qafusion.demo` accounts and locally seeded Northstar Internal Services data. The QAFusion email suffix is a retained technical namespace. This recording demonstrates portfolio evidence, not a live employer system or production deployment.

| Time | Action | Narration | Artifacts to show |
| --- | --- | --- | --- |
| 00:00–00:10 | Open `README.md` and the architecture link. | “Northstar Internal Services is intentionally small: an internal service request target wrapped in a QA automation portfolio, not a production help desk.” | README first screen; Mermaid architecture |
| 00:10–00:25 | Start the local app and sign in as the fictional customer. Create a request with high Business impact. | “The customer journey is backed by FastAPI, SQL persistence, OpenAPI, and the same data used by API and browser automation.” | UI plus `/docs` tab |
| 00:25–00:40 | Sign in as administrator and assign the request; switch to the agent queue. | “Role boundaries are intentional: customers create requests, administrators assign owners, and agents update requests. API and contract tests cover those boundaries.” | Request detail and `tests/api/test_authorization_api.py` |
| 00:40–00:52 | Update status as agent and show the live queue update. | “The update emits an authenticated WebSocket event. Pytest covers it, while the separate Postman WebSocket example is manual because Newman does not execute it.” | UI live update; `tests/websocket` |
| 00:52–01:05 | Show `docs/coverage-matrix.md` and a Playwright test file. | “The matrix maps each workflow to its automation layer. Browser failures preserve screenshot, video, and trace evidence.” | Coverage matrix; `tests/ui_playwright` |
| 01:05–01:18 | Show Postman collection, JMeter plan, and CI workflow. | “Newman provides a chained REST check; JMeter is a small local baseline, not a capacity claim. CI uploads Allure, coverage, UI, and Newman artifacts.” | `postman/`, `performance/`, `.github/workflows/ci.yml` |
| 01:18–01:30 | Show `docs/sample-defects.md` and deployment section in README. | “These defect reports and all data are fictional. The Render address is documented as a pre-deployment pattern; a user-owned GitHub and Render setup is still required.” | Sample defects; README deploy section |

Before recording, run the local reset command, redact any terminal-only tokens from the frame, and do not imply that a cloud URL, CI run, or external tool completed unless you can show that specific evidence.

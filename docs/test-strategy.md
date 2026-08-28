# Test Strategy

Northstar Internal Services uses risk-based QA for a fictional service desk: protect identity and role boundaries first, then request integrity, observable real-time behavior, and usable access on small screens. The objective is decision-quality evidence, not raw test-count theater. Technical tests retain `ticket`, `priority`, and `@qafusion.demo` where the API, storage, or fixture contract requires them; product behavior is described as requests and Business impact.

## Test pyramid and scope

| Layer | Purpose | Examples |
| --- | --- | --- |
| Unit | Fast, deterministic rules | configuration, token/security, cache, seeding |
| API / database / contract | Service boundaries and persisted workflow | auth, authorization, requests, OpenAPI schema, SQL |
| WebSocket | Event delivery and unauthorized rejection | request update event, session validation |
| UI | User-visible critical paths | customer intake, agent workflow, accessibility, mobile |
| Specialized | Interoperability and baseline checks | Postman/Newman, JMeter, Java/C# migration lab |

The repository keeps broad business rules below the UI, with only the high-risk journeys in Playwright. That keeps feedback quick while still exercising real browser behavior.

## Risk model and test data

The highest risks are privilege escalation, cross-user request exposure, invalid state changes, and silent real-time failures. Test data uses only seeded `@qafusion.demo` accounts and unique request markers. `python -m scripts.reset_demo --yes` resets known fictional demo records; it is deliberately explicit and must never target a shared or production database.

Unit and API tests initialize their own state. UI tests use isolated browser contexts. JMeter creates marked records and leaves cleanup to an explicit reset after evidence is saved. The free-hosted profile is checked as a disposable smoke target only because `/tmp` SQLite is ephemeral and no external cache/database is hosted.

## Coverage types

- **Unit:** configuration, security, cache fallback, seed/reset behavior.
- **API and contract:** authentication, authorization, validation, request search/update, and OpenAPI contracts.
- **WebSocket:** authenticated request update events and invalid-session behavior.
- **Database:** SQL persistence and ownership/role constraints.
- **UI, accessibility, mobile:** semantic controls, focusable actions, customer/agent flows, and narrow viewport smoke coverage in `tests/ui_playwright`.
- **Postman/Newman:** a chained REST collection with schema/status/response-time assertions; WebSocket is manual in Postman because Newman 6 does not run it.
- **JMeter:** a 10-user, two-loop local baseline—never a capacity or production claim.
- **Migration:** Java Selenium and C# Playwright login acceptance samples demonstrate migration range; compilation depends on Maven/NuGet availability.

## Determinism, retries, and artifacts

Tests avoid real customer data, fixed ordering assumptions, and arbitrary sleeps. Each runner uses fresh or explicitly reset data, and Playwright uses web-first assertions. Retries are not used to hide a functional regression: reproduce the failure, inspect its request/event trail, and fix the root cause. On UI failure, retain screenshot, video, and trace under `test-results/playwright`; CI collects those with Allure results, coverage, and Newman HTML.

## CI order and release decisions

CI runs Ruff, then unit/assets with coverage, API/contract/WebSocket/database, browser UI, and Newman; report aggregation follows even when an earlier lane fails. The migration lab is manual because external package ecosystems are not always available.

Example release decisions:

- **Do not release** if a customer can access another customer’s request, an admin-only action succeeds for a customer, an API contract breaks, or the critical browser journey fails.
- **Investigate before release** if a WebSocket event is absent, accessibility smoke fails, or the local baseline exceeds its documented threshold.
- **Conditional demo release** is reasonable when core tests pass but an optional migration compile is blocked by Maven/NuGet infrastructure; disclose the limitation and keep the executable evidence attached.

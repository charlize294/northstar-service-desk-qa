# Task 7 report: Remove the UI test socket race

## Status

Implemented and committed as `test: keep dynamic UI server socket bound`.

## Changes

- Replaced the short-lived socket context manager in `tests/conftest.py` with an explicitly managed socket.
- Bound and listened on the dynamically selected socket, passed it to `uvicorn.Server.run(sockets=[port_socket])`, and close it only after shutdown and thread join in `finally`.
- Preserved readiness polling, failure cleanup, session database setup, and fixture yield behavior.
- Added a UI-marked health smoke test that checks `/api/health` repeatedly.

## Verification

- `python -m pytest tests/ui_playwright/test_agent_workflow.py::test_live_server_health_smoke -m ui -q --basetemp=test-results/basetemp-task7`: **1 passed**.
- `python -m ruff check tests/conftest.py tests/ui_playwright/test_agent_workflow.py`: **passed**.
- `git diff --check`: **passed**.
- Focused Playwright file: **1 passed, 5 errors** because Chromium is not installed in this environment (`playwright install` required). The fixture smoke test itself passed and exercised the live Uvicorn server.

## Concerns

The browser executable is unavailable on the current host, so the five existing browser-dependent tests could not run. No application-code concerns identified.

## Round 1 fixes

- Verified the Uvicorn thread has stopped with `thread.is_alive()` after joining, before closing the socket; shutdown failure is surfaced, including readiness-failure cleanup.
- Changed the fixture to function scope and parametrized the health smoke three times, giving each check a fresh dynamically allocated port and server.

### Verification

- `python -m pytest tests/ui_playwright/test_agent_workflow.py::test_live_server_health_smoke -m ui -q --basetemp=test-results/basetemp-task7-fix`: **3 passed**.
- `python -m ruff check tests/conftest.py tests/ui_playwright/test_agent_workflow.py`: **passed**.

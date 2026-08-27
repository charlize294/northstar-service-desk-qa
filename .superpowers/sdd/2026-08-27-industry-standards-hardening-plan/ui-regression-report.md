# UI regression report

## Scope

Updated stale Playwright page-object and UI-test expectations to match the current humanized Northstar Internal Services UI. Technical route/model names, QAFusion compatibility namespaces, and demo email addresses were preserved.

## Files changed

- `tests/ui_playwright/pages/login_page.py`: replaced the removed `Sign in to the service desk` heading assertion with the exact current heading `Sign in to Northstar Internal Services`.
- `tests/ui_playwright/pages/dashboard_page.py`: aligned the request flow with current `Create request`, `Title`, `Description`, and `Create request` controls.
- `tests/ui_playwright/test_mobile_smoke.py`: aligned the form heading assertion with `Create a support request`.
- `tests/ui_playwright/pages/__init__.py`: updated the nearby test-only package docstring to identify Northstar Internal Services.

## Verification

The initial UI attempt without an explicit browser path used the installed Playwright package but failed during browser launch with `BrowserType.launch: spawn EPERM`; no page assertions ran. The repository-local browser bundle was then selected explicitly.

Final UI command:

```powershell
$env:PLAYWRIGHT_BROWSERS_PATH=(Resolve-Path .playwright-browsers).Path
.venv\Scripts\python.exe -m pytest tests/ui_playwright -m ui --basetemp=.pytest-ui-regression-current2 --output=.pytest-ui-regression-output
```

Output:

```text
============================= 11 passed in 16.57s =============================
```

The first repository-local-browser run reached the application and exposed the additional stale request-form expectations (`New request`, old labels, and `Submit a request`); it reported 9 passed and 2 failed with teardown artifact-copy errors caused by existing `test-results/playwright` output paths. Those expectations were corrected, and the final run above passed.

Final non-UI command:

```powershell
.venv\Scripts\python.exe -m pytest -m "not ui" --basetemp=.pytest-non-ui-regression
```

Output:

```text
=============== 130 passed, 1 skipped, 11 deselected in 58.03s ================
```

## Concerns

- Playwright artifact collection can collide with pre-existing files under the configured `test-results/playwright` directory on this Windows workspace; the final UI run used a dedicated output directory.
- The initial no-path browser launch remains environment-specific (`spawn EPERM`); using the repository-local browser bundle avoids that launcher issue.

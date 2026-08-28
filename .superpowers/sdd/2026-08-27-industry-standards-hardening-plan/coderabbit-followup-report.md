# CodeRabbit follow-up report

## Changes

- Updated the ticket assignment flash confirmation to `Owner assigned successfully.` in `app/templates/ticket_detail.html`; the assign form action and redirect are unchanged.
- Rewrote the manual WebSocket connection step in `postman/README.md` to derive the `ws` endpoint from the selected environment's `baseUrl`, preserving its host and port. Documented the required `wsBaseUrl` pairing for the separate reference collection.
- Renamed the Java and C# migration smoke tests to service-queue terminology and changed their exact dashboard heading assertion to `Service queue`. Updated the migration README and asset contract test accordingly.
- Added regression coverage for the owner confirmation and the WebSocket documentation relationship.

## Verification

Commands were run from the repository root with `PLAYWRIGHT_BROWSERS_PATH=.playwright-browsers`.

| Command | Output |
| --- | --- |
| `.venv\\Scripts\\python.exe -m pytest tests/api/test_web_pages.py tests/assets/test_api_performance_assets.py tests/assets/test_migration_lab_assets.py -q` | `28 passed in 12.54s` |
| `.venv\\Scripts\\python.exe -m pytest -q --basetemp=.pytest-coderabbit-full` | `142 passed, 1 skipped in 69.79s` |
| `.venv\\Scripts\\ruff.exe check app tests scripts` | `All checks passed!` |

## Concerns

- The default pytest temp directory is access-restricted in this workspace; the full suite required the repository-local `--basetemp` shown above. The rerun completed successfully.
- Java Maven and .NET migration executions remain dependent on their documented external tool/package availability; the Python asset checks passed.

## Fix Round 1 — JMeter UUID marker flow

### Files changed

- `performance/qafusion-baseline.jmx`: replaced the unsupported parameterized UUID call with a per-iteration JSR223 marker initializer using `${__UUID()}`, then reused `${search_marker}` in the create title, search query, and response assertion.
- `tests/assets/test_api_performance_assets.py`: changed the stale UUID expectation and added assertions covering the valid function, marker initializer, and create/search correlation.
- `docs/superpowers/specs/2026-08-27-industry-standards-hardening-design.md`: corrected the UUID validity and review-verification statements.
- `docs/superpowers/plans/2026-08-27-industry-standards-hardening-plan.md`: corrected the global constraint, Task 8 implementation/test requirements, and Task 9 review instruction.

### TDD evidence

RED command:

```text
.venv\\Scripts\\python.exe -m pytest tests/assets/test_api_performance_assets.py -q
```

RED output:

```text
..F...                                                                   [100%]
1 failed, 5 passed in 0.36s
AssertionError: assert "${__UUID()}" in jmx
```

GREEN command:

```text
.venv\\Scripts\\python.exe -m pytest tests/assets/test_api_performance_assets.py -q
```

GREEN output: `6 passed in 0.03s`.

Lint and diff checks:

```text
.venv\\Scripts\\ruff.exe check tests/assets/test_api_performance_assets.py
All checks passed!
git diff --check
(no output; exit code 0)
```

## Live-server shutdown follow-up

### Files changed

- tests/conftest.py: preserved the initial five-second shutdown join and fast path, then closes the listener and performs one additional bounded five-second join on the slow path before deciding whether to raise.
- tests/unit/test_live_server_cleanup.py: added deterministic lifecycle tests for a thread that stops after listener closure and for a genuinely stuck thread that must still raise after the second join.

### TDD evidence

RED command: .venv/Scripts/python.exe -m pytest tests/unit/test_live_server_cleanup.py -q --basetemp=.pytest-shutdown-red

RED output: FF; 2 failed in 0.40s. The post-close-success case raised RuntimeError: UI test server did not shut down, and the stuck-thread lifecycle assertion showed the missing second join/is_alive events.

GREEN command: .venv/Scripts/python.exe -m pytest tests/unit/test_live_server_cleanup.py -q --basetemp=.pytest-shutdown-green

GREEN output: 2 passed in 0.03s.

### Repeated UI verification

Each run used a unique repository-local basetemp and Playwright output path:

- --basetemp=.pytest-shutdown-ui-1 --output=.pytest-shutdown-output-1: 11 passed in 15.98s
- --basetemp=.pytest-shutdown-ui-2 --output=.pytest-shutdown-output-2: 11 passed in 15.94s
- --basetemp=.pytest-shutdown-ui-3 --output=.pytest-shutdown-output-3: 11 passed in 15.88s

The repository-local browser path was set with PLAYWRIGHT_BROWSERS_PATH=.playwright-browsers.

### Asset, lint, and diff verification

Asset tests: .venv/Scripts/python.exe -m pytest tests/assets/test_api_performance_assets.py tests/assets/test_recruiter_docs.py -q --basetemp=.pytest-shutdown-assets — 23 passed in 0.12s.

Ruff: .venv/Scripts/ruff.exe check tests/conftest.py tests/unit/test_live_server_cleanup.py — All checks passed!

git diff --check — no output; exit code 0.

Implementation commit: 84607a2 test: harden live-server shutdown cleanup.

### Self-review and concerns

- The socket closes on both normal and slow paths; a stuck thread is not masked and still raises the existing RuntimeError.
- The post-close join is bounded and performed exactly once; no sleeps or unbounded waits were introduced.
- Existing untracked uv.lock and .pytest-* artifacts were preserved. No push or merge was performed.

Implementation commit: `f3fa0a9 fix: correct JMeter UUID marker flow`.

### Concerns

- JMeter is not installed in this workspace, so the `.jmx` was validated through XML parsing and asset assertions rather than an actual JMeter run.
- Existing untracked `uv.lock` and generated `.pytest-*` directories were preserved unchanged.

## GitHub PR review fix wave — Unix performance setup

### Files changed

- `performance/README.md`: labeled the Windows PowerShell setup and added a complete executable macOS/Linux `sh` setup. The POSIX flow copies `.env.example`, generates a local 48-character-plus secret with `.venv/bin/python` and `secrets`, replaces exactly the existing `SECRET_KEY=` entry through a Python heredoc, resets demo data, and starts Uvicorn on `127.0.0.1:8000`. The warning never to commit `.env` remains.

### Verification

POSIX syntax validation used the repository Git Bash without executing the setup:

```text
$posix | & 'C:\Program Files\Git\bin\bash.exe' -n
bash -n passed
```

Named asset tests:

```text
.venv\Scripts\python.exe -m pytest tests/assets/test_api_performance_assets.py tests/assets/test_recruiter_docs.py -q --basetemp=.pytest-unix-followup
.......................                                                  [100%]
23 passed in 0.10s
```

Ruff and formatting checks:

```text
.venv\Scripts\ruff.exe check tests/assets
All checks passed!
git diff --check
(no output; exit code 0)
```

### Self-review and concerns

- The POSIX setup avoids GNU-only `sed -i` behavior and refuses to proceed unless `.env` contains exactly one `SECRET_KEY=` entry.
- No source-text README change-detector test was added, per the human-facing documentation ruling.
- No real secret was printed or added to tracked files; the setup generates it only at runtime.
- Existing untracked `uv.lock` and `.pytest-*` directories were preserved. JMeter execution was not required for this documentation-only correction.

## GitHub PR review fix wave

### Findings and files changed

- `.gitignore`: no change. The reported defect is already addressed by the ordered rules `.env`, `.env.*`, and `!.env.example`; the existing CI/Kubernetes asset test covers this contract.
- `app/services/events.py`: timed-out or otherwise stale sockets are closed with WebSocket code `1013`; cleanup remains guaranteed when `close()` itself raises.
- `tests/websocket/test_ticket_events.py`: timeout clients now assert code `1013`, healthy clients remain connected, and close-failure cleanup is covered.
- `performance/README.md`: added standalone Windows and macOS/Linux virtual-environment creation and dependency-install bootstrap steps before any `.venv` command.
- `tests/conftest.py` and `tests/unit/test_live_server_cleanup.py`: extracted and deterministically tested listener teardown so the socket closes before reporting an alive server thread.

### `.gitignore` verification

```text
git check-ignore --no-index -v .env .env.example .env.local
.gitignore:9:.env    .env
.gitignore:11:!.env.example    .env.example
.gitignore:10:.env.*    .env.local
```

The existing `test_local_secret_configuration_requires_an_external_value` assertion also passed.

### TDD evidence

Event RED command:

```text
.venv\\Scripts\\python.exe -m pytest tests/websocket/test_ticket_events.py::test_publish_sends_concurrently_and_disconnects_timed_out_clients -q
```

Event RED output: `1 failed in 2.38s`; the new assertion showed `slow_one.close_codes == []` instead of `[1013]`.

The deterministic cleanup test was first collected before `_shutdown_live_server` existed and produced the expected missing-helper import error (`ImportError: cannot import name '_shutdown_live_server'`). After the helper/control-flow implementation, its behavior passed with the GREEN run below.

GREEN command:

```text
.venv\\Scripts\\python.exe -m pytest tests/websocket/test_ticket_events.py tests/unit/test_live_server_cleanup.py tests/assets/test_api_performance_assets.py tests/assets/test_recruiter_docs.py tests/assets/test_ci_k8s_assets.py -q --basetemp=.pytest-pr-review-wave
```

GREEN output: `42 passed in 9.51s`.

Lint and diff checks:

```text
.venv\\Scripts\\ruff.exe check app/services/events.py tests/conftest.py tests/websocket/test_ticket_events.py tests/unit/test_live_server_cleanup.py
All checks passed!
git diff --check
(no output; exit code 0)
```

## GitHub PR review fix wave — preserve Unix env line endings

### Files changed

- performance/README.md: changed the executable POSIX heredoc to open .env for reading and writing with UTF-8 and newline="", preserving untouched mixed CRLF/LF bytes while retaining the exact-one-SECRET_KEY validation and chosen replacement ending.
- tests/assets/test_api_performance_assets.py: added a behavior-level test that extracts and executes the actual README heredoc in a temporary directory against literal mixed line-ending bytes.

### TDD evidence

RED command:

```text
.venv\Scripts\python.exe -m pytest tests/assets/test_api_performance_assets.py::test_unix_env_setup_heredoc_preserves_mixed_line_endings -q --basetemp=.pytest-env-line-endings-red
```

RED output: F; the subprocess completed but exact byte comparison failed at index 49 (b'\r' != b'\n'), demonstrating universal-newline normalization of an untouched CRLF line.

GREEN command:

```text
.venv\Scripts\python.exe -m pytest tests/assets/test_api_performance_assets.py::test_unix_env_setup_heredoc_preserves_mixed_line_endings -q --basetemp=.pytest-env-line-endings-green-2
```

GREEN output: 1 passed in 0.18s.

### Verification

Complete performance and recruiter asset suites:

```text
.venv\Scripts\python.exe -m pytest tests/assets/test_api_performance_assets.py tests/assets/test_recruiter_docs.py -q --basetemp=.pytest-env-line-endings-assets-2
........................                                                 [100%]
24 passed in 0.24s
```

All README sh blocks were extracted and syntax-checked with repository Git Bash:

```text
$paths = rg --files -g 'README.md'; ... | & 'C:\Program Files\Git\bin\bash.exe' -n
bash -n passed for 4 README sh blocks
```

Ruff and diff checks:

```text
.venv\Scripts\ruff.exe check tests/assets/test_api_performance_assets.py
All checks passed!
git diff --check
(no output; exit code 0)
```

### Self-review and concerns

- The test executes the README heredoc itself rather than duplicating its transformation or checking for newline="" text.
- The runtime secret remains generated only in the disposable shell environment; no secret was printed or added to tracked files.
- The temporary subprocess test directory was repository-local and disposable; the real .env, database, and generated artifacts were not overwritten.
- Existing untracked uv.lock and .pytest-* artifacts were preserved. JMeter was not run because this follow-up changes only the Unix setup heredoc.

## Live-server forced-shutdown follow-up

### Files changed

- tests/conftest.py: on the slow teardown path only, sets server.force_exit before closing the listener and performing the existing second bounded join. The fast path remains unchanged, and genuinely stuck threads still raise RuntimeError.
- tests/unit/test_live_server_cleanup.py: deterministic behavior doubles now require both force_exit and listener closure before the simulated second join can stop, and assert the exact lifecycle order.

### TDD evidence

RED command:

```text
.venv\Scripts\python.exe -m pytest tests/unit/test_live_server_cleanup.py -q --basetemp=.pytest-force-exit-red
```

RED output: FF; 2 failed in 0.35s. The post-close-success case raised RuntimeError: UI test server did not shut down, and the stuck-thread lifecycle assertion showed close before the missing force_exit event and second join.

GREEN command:

```text
.venv\Scripts\python.exe -m pytest tests/unit/test_live_server_cleanup.py -q --basetemp=.pytest-force-exit-green
```

GREEN output: 2 passed in 0.03s.

### Repeated UI verification

With PLAYWRIGHT_BROWSERS_PATH=.playwright-browsers and unique repository-local paths:

- tests/ui_playwright -m ui -q --basetemp=.pytest-force-ui-1 --output=.pytest-force-output-1: 11 passed in 14.38s
- tests/ui_playwright -m ui -q --basetemp=.pytest-force-ui-2 --output=.pytest-force-output-2: 11 passed in 14.24s
- tests/ui_playwright -m ui -q --basetemp=.pytest-force-ui-3 --output=.pytest-force-output-3: 11 passed in 14.18s
- tests/ui_playwright -m ui -q --basetemp=.pytest-force-ui-4 --output=.pytest-force-output-4: 11 passed in 14.38s
- tests/ui_playwright -m ui -q --basetemp=.pytest-force-ui-5 --output=.pytest-force-output-5: 11 passed in 14.30s

Complete pytest gate:

```text
.venv\Scripts\python.exe -m pytest -q --basetemp=.pytest-force-full --output=.pytest-force-output-full
152 passed, 1 skipped in 66.91s
```

### Additional verification

Performance and recruiter assets passed: 24 passed in 0.28s.

Ruff passed for tests/conftest.py and tests/unit/test_live_server_cleanup.py: All checks passed!

git diff --check: no output; exit code 0.

Implementation commit: this follow-up's `test: force bounded live-server shutdown` commit.

### Self-review and concerns

- The force_exit assignment is slow-path-only and occurs before port_socket.close(); no unbounded wait, sleep, retry, or exception swallowing was added.
- The complete pytest gate and all five repeated UI runs passed, so the intermittent teardown did not recur in this verification wave.
- Existing untracked uv.lock and .pytest-* artifacts were preserved. No push or merge was performed.

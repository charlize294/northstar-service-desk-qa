# Live-Server Child-Process Fixture Design

**Date:** 2026-08-28
**Status:** Approved in conversation; pending implementation plan
**Scope:** Playwright test infrastructure only

## Context

The Playwright suite currently starts Uvicorn in a daemon thread for each UI
test. The parent test process asks Uvicorn to exit, closes the listening
socket, and waits for the thread. On Windows, Uvicorn's asyncio Proactor
transport can remain alive after both graceful and forced Uvicorn shutdown
signals. Three incremental thread-cleanup changes failed to make teardown
deterministic. The latest independent full-suite run still ended with 152
passed tests, 1 skipped test, and 1 teardown error because the server thread
remained alive.

The test server therefore needs an ownership boundary that the parent test
runner can stop reliably even when the child event loop or transport cannot
finish its own shutdown.

## Goals

- Preserve the real Playwright-to-HTTP-to-Uvicorn test path.
- Preserve a fresh SQLite database and application instance per UI test.
- Make test-server cleanup deterministic on Windows and portable to Linux.
- Keep the existing `live_server_url` fixture interface so UI tests do not
  need lifecycle-aware changes.
- Produce concise, human-readable startup and cleanup failures.
- Leave production application behavior, branding, and compatibility
  identifiers unchanged.

## Non-goals

- Replacing Playwright with an in-process ASGI client.
- Sharing one database or application instance across UI tests.
- Changing production startup or shutdown behavior.
- Adding a third-party process-management dependency.
- Masking a child process that survives the complete cleanup escalation.

## Chosen Approach

Each `live_server_url` fixture invocation will start one Uvicorn server in a
dedicated Python child process. The fixture will use
`multiprocessing.get_context("spawn")` on every platform so Windows behavior
is exercised consistently. The child process will own the application,
database engine, event loop, server, and listening socket. The parent pytest
process will own the child's lifetime and all cleanup escalation.

This keeps real HTTP behavior while ensuring a stuck Uvicorn event loop cannot
trap pytest inside an unkillable thread.

## Components

### Test-server process helper

A test-only module, expected at `tests/support/live_server_process.py`, will
provide a module-level, spawn-safe child entry point. All child arguments must
be picklable primitives or multiprocessing objects.

The child will:

1. Build the SQLAlchemy engine and session factory from the supplied temporary
   database path.
2. Create the schema and seed demo data.
3. Build the application with test settings.
4. Bind and listen on `127.0.0.1` with port `0`, so the operating system picks
   an available port without a parent-side port race.
5. Send the bound port to the parent through a one-way process connection.
6. Run the real Uvicorn server with the child-owned socket.
7. Observe a multiprocessing stop event and translate it into Uvicorn's
   graceful `should_exit` signal.
8. Close its connection, socket, and database resources in `finally` blocks.

If setup fails before Uvicorn runs, the child will send the exception type and
a concise message to the parent when possible, then exit non-zero.

### Parent fixture

`tests/conftest.py` will keep `live_server_url` as the only public fixture
contract. It will:

1. Allocate the per-test SQLite path.
2. Create the spawn context, one-way status connection, and stop event.
3. Start the child process using the test-server entry point.
4. Close its local copy of the child-only connection endpoint.
5. Wait within a bounded startup period for either a port, a startup error, or
   an unexpected child exit.
6. Poll the real `/api/health` endpoint until it succeeds or the readiness
   timeout expires.
7. Yield `http://127.0.0.1:<port>` to the unchanged Playwright tests.
8. Run the complete cleanup escalation from a `finally` block.

### UI tests

Existing UI tests will continue to request only `live_server_url`. They will
remain unaware of multiprocessing, process communication, and cleanup policy.

## Parent-Child Protocol

The startup connection will carry exactly one structured result:

- `ready` with the selected port; or
- `error` with the child exception type and human-readable message.

The parent will still verify `/api/health` after receiving the port. Reporting
the bound port proves socket allocation, while the health response proves the
application is actually ready to serve Playwright.

The graceful-stop event is one-way. The child will never depend on the parent
remaining responsive after the event is set. If the child event loop or
transport stalls, the parent process controls terminate and kill escalation.

## Cleanup Policy

Cleanup is bounded and runs for successful tests, failed tests, startup
failures, and readiness timeouts:

1. Set the graceful-stop event.
2. Join the child for 5 seconds.
3. If still alive, call `terminate()` and join for another 5 seconds.
4. If still alive, call `kill()` and join for a final 5 seconds.
5. Raise `RuntimeError("UI test server process did not stop")` only if the
   child remains alive after the final join.

A child that exits after `terminate()` or `kill()` counts as successfully
cleaned up because it is disposable, test-only infrastructure. A non-zero
exit before the fixture yields, or after an attempted graceful shutdown that
did not require termination, is reported as an unexpected child failure.

All parent connection endpoints and process handles will be closed after the
child is confirmed stopped. No unbounded join, sleep, or retry loop is allowed.

## Error Handling

- A structured child startup error becomes a concise pytest failure that names
  the exception type and message.
- A child that exits before sending startup status produces a failure that
  includes its exit code.
- A startup-status timeout or health-readiness timeout runs cleanup before
  raising.
- Connection endpoints are closed even when process creation, startup, or
  readiness fails.
- Cleanup reports only an actually surviving process as a cleanup failure.
- Raw internal tracebacks remain available through normal pytest capture when
  they are useful, while fixture-level messages explain the actionable state.

## Testing Strategy

Implementation will follow test-driven development. The regression tests must
exercise real spawned processes instead of relying only on mocks or thread
doubles.

Required coverage:

1. A real spawned helper that ignores the graceful-stop event is terminated by
   the parent and leaves no live child process.
2. Normal graceful child shutdown completes without termination.
3. Startup errors cross the process boundary and remain human-readable.
4. Startup-status and readiness timeouts run cleanup without leaving a child.
5. Terminate and kill escalation paths are covered independently.
6. A real child starts Uvicorn, serves `/api/health` over HTTP, and stops with
   no surviving process.

The old thread-specific cleanup tests in
`tests/unit/test_live_server_cleanup.py` will be replaced or rewritten to
cover the new process lifecycle. Tests will assert observable outcomes such as
process liveness, HTTP responses, and raised errors; they will not merely scan
source text or assert the existence of mocks.

## Acceptance Criteria

- All existing Playwright test bodies remain unchanged.
- The complete UI suite passes five consecutive runs with unique repository-
  local `--basetemp` and `--output` paths.
- The complete pytest suite passes after the repeated UI runs.
- No test-server process remains alive after any lifecycle test or UI suite
  run.
- Ruff passes for every changed Python file.
- `git diff --check` produces no errors.
- `uv.lock` and every `.pytest-*` directory remain untracked and unmodified.
- No production application file, branding string, compatibility identifier,
  GitHub conversation, remote branch, or deployment is changed by this work.

## Expected Implementation Surface

- Add `tests/support/__init__.py` if the support package requires it.
- Add `tests/support/live_server_process.py`.
- Update `tests/conftest.py` to replace the thread-owned Uvicorn lifecycle with
  the process-owned lifecycle.
- Replace or update `tests/unit/test_live_server_cleanup.py` with process
  lifecycle coverage.
- Add a focused integration test only if the fixture-level real HTTP coverage
  cannot clearly prove the child process contract.

No new runtime or test dependency is required.

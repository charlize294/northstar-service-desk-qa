# Process-Isolated UI Test Server Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the intermittent thread-owned Playwright test server with a real HTTP Uvicorn server whose lifetime is owned by a deterministically stoppable child process.

**Architecture:** Each `live_server_url` fixture invocation starts one child with Python's cross-platform `spawn` context. The child owns SQLite setup, the FastAPI application, Uvicorn, its event loop, and its listening socket; the pytest parent owns bounded graceful, terminate, and kill escalation while leaving existing UI tests unchanged.

**Tech Stack:** Python 3.12+, pytest, multiprocessing `spawn`, FastAPI, Uvicorn, SQLAlchemy, SQLite, Playwright

**Spec:** `docs/superpowers/specs/2026-08-28-live-server-process-fixture-design.md`

## Global Constraints

- Preserve the real Playwright-to-HTTP-to-Uvicorn path.
- Preserve one fresh SQLite database and application instance per UI test.
- Use `multiprocessing.get_context("spawn")` on Windows and Linux.
- The child process binds `127.0.0.1` with port `0`; the parent must not reserve and release a port before child startup.
- Keep `live_server_url` as the public fixture interface; existing Playwright test bodies remain unchanged.
- Cleanup waits 5 seconds after graceful stop, 5 seconds after `terminate()`, and 5 seconds after `kill()`.
- Raise `RuntimeError("UI test server process did not stop")` only when the process remains alive after the final kill join.
- A child stopped by terminate or kill counts as successfully cleaned up.
- Add no runtime or test dependency and modify no production application file.
- Preserve `Northstar Internal Services` branding and all compatibility identifiers.
- Preserve untracked `uv.lock` and every `.pytest-*` directory; never use `git add .`.
- Do not push, merge, reply on GitHub, resolve review conversations, or bypass branch protections.

---

## File Structure

- `tests/support/__init__.py`: marks the focused test-support package and documents its test-only purpose.
- `tests/support/live_server_process.py`: owns process shutdown escalation, child Uvicorn startup, parent-child status protocol, health readiness, and the context-manager API.
- `tests/unit/test_live_server_cleanup.py`: replaces misleading thread doubles with real spawned-process lifecycle and real HTTP regression coverage.
- `tests/conftest.py`: delegates only the `live_server_url` fixture to the process helper and retains all unrelated fixtures unchanged.

### Task 1: Cross-platform process shutdown escalation

**Files:**
- Create: `tests/support/__init__.py`
- Create: `tests/support/live_server_process.py`
- Modify: `tests/unit/test_live_server_cleanup.py`

**Interfaces:**
- Consumes: Python `multiprocessing.process.BaseProcess` and `multiprocessing.synchronize.Event`.
- Produces: `ShutdownStage = Literal["graceful", "terminated", "killed"]` and `stop_server_process(process: BaseProcess, stop_event: Event, timeout: float = 5.0) -> ShutdownStage` for Task 2.

- [ ] **Step 1: Replace the thread tests with real spawned-process regression tests**

Replace `tests/unit/test_live_server_cleanup.py` with this initial content:

```python
import time
from multiprocessing import get_context

import pytest

from tests.support.live_server_process import stop_server_process


def _stop_when_signaled(stop_event, ready_event) -> None:
    ready_event.set()
    stop_event.wait()


def _ignore_stop_signal(_stop_event, ready_event) -> None:
    ready_event.set()
    while True:
        time.sleep(0.05)


def _close_process(process) -> None:
    if process.is_alive():
        process.kill()
        process.join(timeout=5)
    process.close()


def test_process_cleanup_stops_a_real_child_gracefully() -> None:
    context = get_context("spawn")
    stop_event = context.Event()
    ready_event = context.Event()
    process = context.Process(
        target=_stop_when_signaled,
        args=(stop_event, ready_event),
    )
    process.start()
    assert ready_event.wait(timeout=5)

    try:
        stage = stop_server_process(process, stop_event, timeout=1)
        assert stage == "graceful"
        assert not process.is_alive()
    finally:
        _close_process(process)


def test_process_cleanup_terminates_a_real_child_that_ignores_graceful_stop() -> None:
    context = get_context("spawn")
    stop_event = context.Event()
    ready_event = context.Event()
    process = context.Process(
        target=_ignore_stop_signal,
        args=(stop_event, ready_event),
    )
    process.start()
    assert ready_event.wait(timeout=5)

    try:
        stage = stop_server_process(process, stop_event, timeout=1)
        assert stage == "terminated"
        assert not process.is_alive()
    finally:
        _close_process(process)


def test_process_cleanup_kills_a_real_child_when_terminate_does_not_stop_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    context = get_context("spawn")
    stop_event = context.Event()
    ready_event = context.Event()
    process = context.Process(
        target=_ignore_stop_signal,
        args=(stop_event, ready_event),
    )
    process.start()
    assert ready_event.wait(timeout=5)
    monkeypatch.setattr(process, "terminate", lambda: None)

    try:
        stage = stop_server_process(process, stop_event, timeout=1)
        assert stage == "killed"
        assert not process.is_alive()
    finally:
        _close_process(process)
```

- [ ] **Step 2: Run the focused tests and verify RED**

Run:

```powershell
& '.\.venv\Scripts\python.exe' -m pytest tests\unit\test_live_server_cleanup.py -q --basetemp=.pytest-process-cleanup-red
```

Expected: collection fails because `tests.support.live_server_process` or `stop_server_process` does not exist. This is the missing process-lifecycle behavior, not a test typo.

- [ ] **Step 3: Add the minimal shutdown implementation**

Create `tests/support/__init__.py`:

```python
"""Shared infrastructure used only by the automated test suite."""
```

Create `tests/support/live_server_process.py`:

```python
from multiprocessing.process import BaseProcess
from multiprocessing.synchronize import Event as EventType
from typing import Literal

ShutdownStage = Literal["graceful", "terminated", "killed"]


def stop_server_process(
    process: BaseProcess,
    stop_event: EventType,
    timeout: float = 5.0,
) -> ShutdownStage:
    """Stop one test-server child with bounded cleanup escalation."""

    stop_event.set()
    process.join(timeout=timeout)
    if not process.is_alive():
        return "graceful"

    process.terminate()
    process.join(timeout=timeout)
    if not process.is_alive():
        return "terminated"

    process.kill()
    process.join(timeout=timeout)
    if process.is_alive():
        raise RuntimeError("UI test server process did not stop")
    return "killed"
```

- [ ] **Step 4: Run focused tests and verify GREEN**

Run:

```powershell
& '.\.venv\Scripts\python.exe' -m pytest tests\unit\test_live_server_cleanup.py -q --basetemp=.pytest-process-cleanup-green
```

Expected: `3 passed`, with no surviving child process or teardown warning.

- [ ] **Step 5: Run static checks for the task**

Run:

```powershell
& '.\.venv\Scripts\ruff.exe' check tests\support\__init__.py tests\support\live_server_process.py tests\unit\test_live_server_cleanup.py
git diff --check
```

Expected: Ruff reports `All checks passed!`; `git diff --check` prints nothing.

- [ ] **Step 6: Commit Task 1 explicitly**

```powershell
git add tests/support/__init__.py tests/support/live_server_process.py tests/unit/test_live_server_cleanup.py
git commit -m "test: add process cleanup escalation"
```

### Task 2: Spawned Uvicorn server and fixture integration

**Files:**
- Modify: `tests/support/live_server_process.py`
- Modify: `tests/unit/test_live_server_cleanup.py`
- Modify: `tests/conftest.py:1-20,108-163`

**Interfaces:**
- Consumes: Task 1's `ShutdownStage` and `stop_server_process` without renaming or changing their behavior.
- Produces: `LiveServerHandle`, `start_live_server(database_path: Path, startup_timeout: float = 10.0, readiness_timeout: float = 10.0) -> LiveServerHandle`, and `running_live_server(database_path: Path) -> Iterator[str]`.
- Preserves: pytest fixture `live_server_url(tmp_path_factory) -> Generator[str, None, None]`.

- [ ] **Step 1: Add real server, startup failure, and timeout tests before implementation**

Keep the three Task 1 tests and add these imports, helpers, and tests to `tests/unit/test_live_server_cleanup.py`:

```python
import json
from multiprocessing import active_children
from urllib.request import urlopen

from tests.support import live_server_process
from tests.support.live_server_process import start_live_server


def _active_child_pids() -> set[int]:
    return {process.pid for process in active_children() if process.pid is not None}


def _silent_startup_worker(_database_path, status_sender, stop_event) -> None:
    stop_event.wait()
    status_sender.close()


def test_spawned_live_server_serves_real_health_endpoint_and_stops(tmp_path) -> None:
    handle = start_live_server(tmp_path / "ui-tests.db")
    child_pid = handle.process.pid
    assert child_pid is not None

    try:
        with urlopen(f"{handle.url}/api/health", timeout=2) as response:
            assert response.status == 200
            assert json.load(response) == {
                "service": "Northstar Internal Services",
                "environment": "test",
            }
    finally:
        handle.stop(timeout=2)

    assert child_pid not in _active_child_pids()


def test_spawned_live_server_reports_child_startup_error_and_cleans_up(tmp_path) -> None:
    children_before = _active_child_pids()

    with pytest.raises(
        RuntimeError,
        match=r"UI test server failed to start: OperationalError: .*unable to open database file",
    ):
        start_live_server(tmp_path / "missing" / "ui-tests.db", startup_timeout=5)

    assert _active_child_pids() == children_before


def test_spawned_live_server_times_out_waiting_for_startup_status_and_cleans_up(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    children_before = _active_child_pids()
    monkeypatch.setattr(live_server_process, "run_live_server", _silent_startup_worker)

    with pytest.raises(RuntimeError, match="did not report startup status"):
        start_live_server(tmp_path / "ui-tests.db", startup_timeout=0.1)

    assert _active_child_pids() == children_before


def test_spawned_live_server_readiness_timeout_cleans_up(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    children_before = _active_child_pids()

    def _unreachable(_url, *, timeout):
        raise OSError("health endpoint unavailable")

    monkeypatch.setattr(live_server_process, "urlopen", _unreachable)

    with pytest.raises(RuntimeError, match="did not become ready"):
        start_live_server(
            tmp_path / "ui-tests.db",
            startup_timeout=5,
            readiness_timeout=0.2,
        )

    assert _active_child_pids() == children_before
```

- [ ] **Step 2: Run the expanded focused tests and verify RED**

Run:

```powershell
& '.\.venv\Scripts\python.exe' -m pytest tests\unit\test_live_server_cleanup.py -q --basetemp=.pytest-live-process-red
```

Expected: collection fails because `start_live_server` and the child-server interface do not exist. The three Task 1 tests remain conceptually covered by the same run.

- [ ] **Step 3: Implement the complete process-owned live server**

Replace `tests/support/live_server_process.py` with:

```python
import os
import socket
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from multiprocessing import get_context
from multiprocessing.connection import Connection
from multiprocessing.process import BaseProcess
from multiprocessing.synchronize import Event as EventType
from pathlib import Path
from typing import Literal
from urllib.request import urlopen

import uvicorn
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import sessionmaker

ShutdownStage = Literal["graceful", "terminated", "killed"]
StartupMessage = (
    tuple[Literal["ready"], int]
    | tuple[Literal["error"], str, str]
)


def stop_server_process(
    process: BaseProcess,
    stop_event: EventType,
    timeout: float = 5.0,
) -> ShutdownStage:
    """Stop one test-server child with bounded cleanup escalation."""

    stop_event.set()
    process.join(timeout=timeout)
    if not process.is_alive():
        return "graceful"

    process.terminate()
    process.join(timeout=timeout)
    if not process.is_alive():
        return "terminated"

    process.kill()
    process.join(timeout=timeout)
    if process.is_alive():
        raise RuntimeError("UI test server process did not stop")
    return "killed"


def _forward_stop_signal(stop_event: EventType, server: uvicorn.Server) -> None:
    stop_event.wait()
    server.should_exit = True


def run_live_server(
    database_path: str,
    status_sender: Connection,
    stop_event: EventType,
) -> None:
    """Build and run the real test application inside the child process."""

    os.environ.setdefault("SECRET_KEY", "t" * 32)
    from app.config import Settings
    from app.main import create_app
    from app.models import Base
    from app.services.seed import seed_demo_data

    engine: Engine | None = None
    port_socket: socket.socket | None = None
    startup_reported = False
    try:
        database_url = f"sqlite:///{Path(database_path).as_posix()}"
        engine = create_engine(
            database_url,
            connect_args={"check_same_thread": False},
        )
        Base.metadata.create_all(engine)
        factory = sessionmaker(bind=engine, expire_on_commit=False)
        with factory() as session:
            seed_demo_data(session)
            session.commit()

        settings = Settings(
            app_env="test",
            secret_key="t" * 32,
            database_url=database_url,
            demo_data_reset_on_start=False,
        )
        application = create_app(settings=settings, session_factory=factory)
        port_socket = socket.socket()
        port_socket.bind(("127.0.0.1", 0))
        port_socket.listen()
        port = port_socket.getsockname()[1]
        server = uvicorn.Server(
            uvicorn.Config(
                application,
                host="127.0.0.1",
                port=port,
                log_level="warning",
            )
        )
        threading.Thread(
            target=_forward_stop_signal,
            args=(stop_event, server),
            daemon=True,
        ).start()
        status_sender.send(("ready", port))
        startup_reported = True
        server.run(sockets=[port_socket])
    except Exception as exc:
        if not startup_reported:
            try:
                status_sender.send(("error", type(exc).__name__, str(exc)))
            except (BrokenPipeError, EOFError, OSError):
                pass
        raise
    finally:
        status_sender.close()
        if port_socket is not None:
            port_socket.close()
        if engine is not None:
            engine.dispose()


def _receive_startup_message(
    status_receiver: Connection,
    process: BaseProcess,
    timeout: float,
) -> StartupMessage:
    if not status_receiver.poll(timeout):
        if process.exitcode is not None:
            raise RuntimeError(
                "UI test server process exited before reporting startup status "
                f"(exit code {process.exitcode})"
            )
        raise RuntimeError("UI test server did not report startup status")
    try:
        return status_receiver.recv()
    except EOFError as exc:
        raise RuntimeError(
            "UI test server process exited before reporting startup status "
            f"(exit code {process.exitcode})"
        ) from exc


def _wait_for_health(url: str, process: BaseProcess, timeout: float) -> None:
    deadline = time.monotonic() + timeout
    last_error: OSError | None = None
    while time.monotonic() < deadline:
        if process.exitcode is not None:
            raise RuntimeError(
                "UI test server process exited before becoming ready "
                f"(exit code {process.exitcode})"
            )
        try:
            with urlopen(f"{url}/api/health", timeout=1) as response:
                if response.status == 200:
                    return
        except OSError as exc:
            last_error = exc
        time.sleep(0.1)
    raise RuntimeError("UI test server did not become ready") from last_error


@dataclass
class LiveServerHandle:
    url: str
    process: BaseProcess
    stop_event: EventType
    _shutdown_stage: ShutdownStage | None = field(default=None, init=False)

    def stop(self, timeout: float = 5.0) -> ShutdownStage:
        if self._shutdown_stage is not None:
            return self._shutdown_stage

        stage = stop_server_process(self.process, self.stop_event, timeout)
        exitcode = self.process.exitcode
        self._shutdown_stage = stage
        self.process.close()
        if stage == "graceful" and exitcode not in (0, None):
            raise RuntimeError(
                f"UI test server process exited unexpectedly (exit code {exitcode})"
            )
        return stage


def start_live_server(
    database_path: Path,
    startup_timeout: float = 10.0,
    readiness_timeout: float = 10.0,
) -> LiveServerHandle:
    """Start one real HTTP test server and return its owned process handle."""

    context = get_context("spawn")
    status_receiver, status_sender = context.Pipe(duplex=False)
    stop_event = context.Event()
    process = context.Process(
        target=run_live_server,
        args=(str(database_path), status_sender, stop_event),
        daemon=True,
    )
    started = False
    try:
        process.start()
        started = True
        status_sender.close()
        message = _receive_startup_message(status_receiver, process, startup_timeout)
        if message[0] == "error":
            _, error_type, error_message = message
            raise RuntimeError(
                f"UI test server failed to start: {error_type}: {error_message}"
            )
        if message[0] != "ready":
            raise RuntimeError("UI test server returned invalid startup status")
        _, port = message
        url = f"http://127.0.0.1:{port}"
        _wait_for_health(url, process, readiness_timeout)
        return LiveServerHandle(url=url, process=process, stop_event=stop_event)
    except BaseException:
        if started:
            try:
                stop_server_process(process, stop_event)
            finally:
                if not process.is_alive():
                    process.close()
        raise
    finally:
        status_sender.close()
        status_receiver.close()


@contextmanager
def running_live_server(database_path: Path) -> Iterator[str]:
    """Yield one real HTTP server URL and always reclaim its child process."""

    handle = start_live_server(database_path)
    try:
        yield handle.url
    finally:
        handle.stop()
```

- [ ] **Step 4: Run the expanded focused tests and verify GREEN**

Run:

```powershell
& '.\.venv\Scripts\python.exe' -m pytest tests\unit\test_live_server_cleanup.py -q --basetemp=.pytest-live-process-green
```

Expected: `7 passed`. The real health test returns the exact Northstar test payload, and every child PID disappears from `multiprocessing.active_children()`.

- [ ] **Step 5: Delegate the existing fixture to the process helper**

In `tests/conftest.py`, remove the now-unused imports:

```python
import socket
import threading
import time
from urllib.request import urlopen

import uvicorn
```

Add:

```python
from tests.support.live_server_process import running_live_server
```

Delete `_shutdown_live_server` entirely and replace `live_server_url` with:

```python
@pytest.fixture
def live_server_url(tmp_path_factory) -> Generator[str, None, None]:
    database_path = tmp_path_factory.mktemp("qafusion-ui") / "ui-tests.db"
    with running_live_server(database_path) as url:
        yield url
```

Do not change any other fixture or any Playwright test body.

- [ ] **Step 6: Run the focused lifecycle tests after fixture integration**

Run:

```powershell
& '.\.venv\Scripts\python.exe' -m pytest tests\unit\test_live_server_cleanup.py -q --basetemp=.pytest-live-process-fixture
```

Expected: `7 passed` with no child-process or resource warnings.

- [ ] **Step 7: Run the complete UI suite five consecutive times**

Run from PowerShell:

```powershell
$env:PLAYWRIGHT_BROWSERS_PATH='.playwright-browsers'
1..5 | ForEach-Object {
    & '.\.venv\Scripts\python.exe' -m pytest tests\ui_playwright -m ui -q `
        --basetemp=".pytest-process-ui-$($_)" `
        --output=".pytest-process-output-$($_)"
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
```

Expected: each run reports `11 passed`; none reports teardown errors, warnings about live children, or a surviving server process.

- [ ] **Step 8: Run the complete pytest suite**

Run:

```powershell
$env:PLAYWRIGHT_BROWSERS_PATH='.playwright-browsers'
& '.\.venv\Scripts\python.exe' -m pytest -q `
    --basetemp=.pytest-process-full `
    --output=.pytest-process-output-full
```

Expected: `152 passed, 1 skipped`, zero errors, and zero live-server teardown failures.

- [ ] **Step 9: Run final static checks**

Run:

```powershell
& '.\.venv\Scripts\ruff.exe' check tests\conftest.py tests\support\__init__.py tests\support\live_server_process.py tests\unit\test_live_server_cleanup.py
git diff --check
```

Expected: Ruff reports `All checks passed!`; `git diff --check` prints nothing.

- [ ] **Step 10: Commit Task 2 explicitly**

```powershell
git add tests/conftest.py tests/support/live_server_process.py tests/unit/test_live_server_cleanup.py
git commit -m "test: isolate live server in child process"
```

## Final Review Gate

After Task 2 passes its scoped task review:

1. Generate one whole-range review package from the commit before Task 1 through Task 2 HEAD.
2. Dispatch one final reviewer with the approved spec, this plan, both task reports, and the review package.
3. Treat every Critical or Important finding as blocking; fix through the subagent-driven review loop.
4. Re-run the focused lifecycle tests, five UI-suite runs, complete pytest suite, Ruff, and `git diff --check` after any final-review code change.
5. Do not push or resolve the GitHub conversation until the final review and fresh verification are both clean.

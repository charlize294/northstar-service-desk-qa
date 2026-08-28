import json
import time
from multiprocessing import active_children, get_context
from urllib.request import urlopen

import pytest

from tests.support import live_server_process
from tests.support.live_server_process import start_live_server, stop_server_process


def _active_child_pids() -> set[int]:
    return {process.pid for process in active_children() if process.pid is not None}


def _silent_startup_worker(_database_path, status_sender, stop_event) -> None:
    stop_event.wait()
    status_sender.close()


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

    try:
        assert ready_event.wait(timeout=5)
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

    try:
        assert ready_event.wait(timeout=5)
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

    try:
        assert ready_event.wait(timeout=5)
        monkeypatch.setattr(process, "terminate", lambda: None)
        stage = stop_server_process(process, stop_event, timeout=1)
        assert stage == "killed"
        assert not process.is_alive()
    finally:
        _close_process(process)


def test_spawned_live_server_serves_real_health_endpoint_and_stops(tmp_path) -> None:
    handle = start_live_server(tmp_path / "ui-tests.db")
    child_pid = handle.process.pid
    assert child_pid is not None

    try:
        with urlopen(f"{handle.url}/api/health", timeout=2) as response:
            assert response.status == 200
            assert json.load(response) == {
                "status": "ok",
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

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

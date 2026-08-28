import pytest
from conftest import _shutdown_live_server


class _Server:
    should_exit = False


class _Socket:
    def __init__(self, events):
        self.events = events
        self.closed = False

    def close(self):
        self.events.append("close")
        self.closed = True


class _Thread:
    def __init__(self, events, port_socket, stops_after_close):
        self.events = events
        self.port_socket = port_socket
        self.stops_after_close = stops_after_close
        self.alive = True
        self.joins = 0

    def join(self, timeout):
        self.events.append(("join", timeout))
        self.joins += 1
        if self.joins == 2 and self.stops_after_close and self.port_socket.closed:
            self.alive = False

    def is_alive(self):
        self.events.append("is_alive")
        return self.alive


def test_live_server_cleanup_rejoins_after_socket_close_before_success():
    events = []
    port_socket = _Socket(events)
    thread = _Thread(events, port_socket, stops_after_close=True)

    _shutdown_live_server(_Server(), thread, port_socket)

    assert events == [("join", 5), "is_alive", "close", ("join", 5), "is_alive"]


def test_live_server_cleanup_closes_socket_before_reporting_stuck_thread():
    events = []
    port_socket = _Socket(events)
    thread = _Thread(events, port_socket, stops_after_close=False)

    with pytest.raises(RuntimeError, match="did not shut down"):
        _shutdown_live_server(_Server(), thread, port_socket)

    assert events == [("join", 5), "is_alive", "close", ("join", 5), "is_alive"]

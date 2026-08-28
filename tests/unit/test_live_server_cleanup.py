import pytest
from conftest import _shutdown_live_server


class _Server:
    def __init__(self, events):
        self.events = events
        self.should_exit = False
        self._force_exit = False

    @property
    def force_exit(self):
        return self._force_exit

    @force_exit.setter
    def force_exit(self, value):
        self.events.append("force_exit")
        self._force_exit = value


class _Socket:
    def __init__(self, events):
        self.events = events
        self.closed = False

    def close(self):
        self.events.append("close")
        self.closed = True


class _Thread:
    def __init__(self, events, server, port_socket, stops_after_close):
        self.events = events
        self.server = server
        self.port_socket = port_socket
        self.stops_after_close = stops_after_close
        self.alive = True
        self.joins = 0

    def join(self, timeout):
        self.events.append(("join", timeout))
        self.joins += 1
        if (
            self.joins == 2
            and self.stops_after_close
            and self.server.force_exit
            and self.port_socket.closed
        ):
            self.alive = False

    def is_alive(self):
        self.events.append("is_alive")
        return self.alive


def test_live_server_cleanup_rejoins_after_socket_close_before_success():
    events = []
    port_socket = _Socket(events)
    server = _Server(events)
    thread = _Thread(events, server, port_socket, stops_after_close=True)

    _shutdown_live_server(server, thread, port_socket)

    assert events == [
        ("join", 5),
        "is_alive",
        "force_exit",
        "close",
        ("join", 5),
        "is_alive",
    ]


def test_live_server_cleanup_closes_socket_before_reporting_stuck_thread():
    events = []
    port_socket = _Socket(events)
    server = _Server(events)
    thread = _Thread(events, server, port_socket, stops_after_close=False)

    with pytest.raises(RuntimeError, match="did not shut down"):
        _shutdown_live_server(server, thread, port_socket)

    assert events == [
        ("join", 5),
        "is_alive",
        "force_exit",
        "close",
        ("join", 5),
        "is_alive",
    ]

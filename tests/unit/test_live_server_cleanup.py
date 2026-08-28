import pytest
from conftest import _shutdown_live_server


def test_live_server_cleanup_closes_socket_before_reporting_alive_thread():
    events = []

    class Server:
        should_exit = False

    class Thread:
        def join(self, timeout):
            events.append(("join", timeout))

        def is_alive(self):
            events.append("is_alive")
            return True

    class Socket:
        def close(self):
            events.append("close")

    with pytest.raises(RuntimeError, match="did not shut down"):
        _shutdown_live_server(Server(), Thread(), Socket())

    assert events == [("join", 5), "is_alive", "close"]

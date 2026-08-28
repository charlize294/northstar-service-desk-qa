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
StartupMessage = tuple[Literal["ready"], int] | tuple[Literal["error"], str, str]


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

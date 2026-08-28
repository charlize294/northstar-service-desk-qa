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

"""In-memory per-run event queues that feed the SSE stream.

Single-process, single-user tool — a dict of lists is sufficient and explainable.
"""
import threading

_queues: dict[str, list] = {}
_lock = threading.Lock()


def reset(run_id: str) -> None:
    with _lock:
        _queues[run_id] = []


def emit(run_id: str, event: dict) -> None:
    with _lock:
        _queues.setdefault(run_id, []).append(event)


def drain(run_id: str) -> list:
    with _lock:
        items = _queues.get(run_id, [])
        _queues[run_id] = []
        return items

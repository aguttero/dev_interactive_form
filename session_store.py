import threading
import time
import uuid
from typing import Any

SESSION_TTL = 7200  # 2 hours in seconds

store: dict[str, dict[str, Any]] = {}
_lock = threading.Lock()


def _now() -> float:
    return time.time()


def create_session(data: dict[str, Any]) -> str:
    session_id = uuid.uuid4().hex
    data["_created_at"] = _now()
    with _lock:
        store[session_id] = data
    return session_id


def get_session(session_id: str) -> dict[str, Any] | None:
    with _lock:
        session = store.get(session_id)
        if session is None:
            return None
        if _now() - session["_created_at"] > SESSION_TTL:
            del store[session_id]
            return None
        return session


def update_session(session_id: str, key: str, value: Any) -> None:
    with _lock:
        session = store.get(session_id)
        if session is not None:
            session[key] = value


def delete_session(session_id: str) -> None:
    with _lock:
        store.pop(session_id, None)


def cleanup_expired() -> int:
    now = _now()
    removed = 0
    with _lock:
        expired = [
            sid for sid, s in store.items()
            if now - s.get("_created_at", 0) > SESSION_TTL
        ]
        for sid in expired:
            del store[sid]
            removed += 1
    return removed

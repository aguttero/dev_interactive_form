import threading
import time

import pytest

import session_store
from session_store import (
    SESSION_TTL,
    cleanup_expired,
    create_session,
    delete_session,
    get_session,
    update_session,
)


@pytest.fixture(autouse=True)
def _clear_store():
    with session_store._lock:
        session_store.store.clear()
    yield


class TestCreateSession:
    def test_returns_hex_string(self):
        sid = create_session({"name": "test"})
        assert isinstance(sid, str)
        assert len(sid) == 32
        assert all(c in "0123456789abcdef" for c in sid)

    def test_stores_data_with_created_at(self):
        sid = create_session({"name": "test"})
        stored = get_session(sid)
        assert stored is not None
        assert stored["name"] == "test"
        assert "_created_at" in stored
        assert isinstance(stored["_created_at"], float)

    def test_mutates_input_dict(self):
        data = {"name": "alice"}
        create_session(data)
        assert "_created_at" in data

    def test_each_session_has_unique_id(self):
        sid1 = create_session({"n": 1})
        sid2 = create_session({"n": 2})
        assert sid1 != sid2

    def test_created_at_is_recent(self):
        before = time.time()
        sid = create_session({"x": 1})
        after = time.time()
        stored = get_session(sid)
        assert stored is not None
        assert before <= stored["_created_at"] <= after


class TestGetSession:
    def test_returns_data_for_valid_id(self):
        sid = create_session({"foo": "bar"})
        session = get_session(sid)
        assert session is not None
        assert session["foo"] == "bar"

    def test_returns_none_for_nonexistent_id(self):
        assert get_session("nonexistent") is None
        assert get_session("") is None
        assert get_session("not-a-valid-session-id-at-all-123") is None

    def test_returns_none_when_expired(self, monkeypatch):
        sid = create_session({"x": 1})
        future = time.time() + SESSION_TTL + 1
        monkeypatch.setattr(session_store, "_now", lambda: future)
        assert get_session(sid) is None

    def test_auto_deletes_expired_session(self, monkeypatch):
        sid = create_session({"x": 1})
        future = time.time() + SESSION_TTL + 1
        monkeypatch.setattr(session_store, "_now", lambda: future)
        get_session(sid)
        with session_store._lock:
            assert sid not in session_store.store

    def test_still_valid_before_expiry(self, monkeypatch):
        sid = create_session({"x": 1})
        near_future = time.time() + SESSION_TTL - 1
        monkeypatch.setattr(session_store, "_now", lambda: near_future)
        assert get_session(sid) is not None

    def test_still_valid_at_exact_boundary(self, monkeypatch):
        sid = create_session({"x": 1})
        stored = get_session(sid)
        assert stored is not None
        boundary = stored["_created_at"] + SESSION_TTL
        monkeypatch.setattr(session_store, "_now", lambda: boundary)
        assert get_session(sid) is not None

    def test_does_not_affect_other_sessions(self, monkeypatch):
        sid1 = create_session({"n": 1})
        sid2 = create_session({"n": 2})
        assert get_session(sid2) is not None
        future = time.time() + SESSION_TTL + 1
        monkeypatch.setattr(session_store, "_now", lambda: future)
        assert get_session(sid1) is None
        assert get_session(sid2) is None


class TestUpdateSession:
    def test_merges_key_value(self):
        sid = create_session({"a": 1})
        update_session(sid, "b", 2)
        session = get_session(sid)
        assert session is not None
        assert session["a"] == 1
        assert session["b"] == 2

    def test_overwrites_existing_key(self):
        sid = create_session({"a": 1})
        update_session(sid, "a", 99)
        session = get_session(sid)
        assert session is not None
        assert session["a"] == 99

    def test_no_op_for_nonexistent_session(self):
        update_session("nonexistent", "a", 1)
        with session_store._lock:
            assert "nonexistent" not in session_store.store

    def test_no_op_for_empty_id(self):
        update_session("", "a", 1)
        with session_store._lock:
            assert "" not in session_store.store


class TestDeleteSession:
    def test_removes_session(self):
        sid = create_session({"x": 1})
        delete_session(sid)
        assert get_session(sid) is None
        with session_store._lock:
            assert sid not in session_store.store

    def test_no_op_for_nonexistent(self):
        delete_session("nonexistent")
        with session_store._lock:
            assert "nonexistent" not in session_store.store

    def test_no_op_for_empty_id(self):
        delete_session("")


class TestCleanupExpired:
    def test_removes_only_expired(self, monkeypatch):
        sid_old = create_session({"n": 1})
        sid_new = create_session({"n": 2})
        future = time.time() + SESSION_TTL + 1
        monkeypatch.setattr(session_store, "_now", lambda: future)
        removed = cleanup_expired()
        assert removed == 2
        assert get_session(sid_old) is None
        assert get_session(sid_new) is None

    def test_leaves_active_sessions(self):
        create_session({"n": 1})
        create_session({"n": 2})
        removed = cleanup_expired()
        assert removed == 0
        with session_store._lock:
            assert len(session_store.store) == 2

    def test_returns_count_of_removed(self, monkeypatch):
        for i in range(3):
            create_session({"n": i})
        future = time.time() + SESSION_TTL + 1
        monkeypatch.setattr(session_store, "_now", lambda: future)
        removed = cleanup_expired()
        assert removed == 3


class TestThreadSafety:
    def test_concurrent_creates_do_not_corrupt(self):
        barrier = threading.Barrier(20)
        results = []

        def worker():
            barrier.wait()
            sid = create_session({"worker": threading.get_ident()})
            results.append(sid)

        threads = [threading.Thread(target=worker) for _ in range(20)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert len(results) == 20
        assert len(set(results)) == 20
        with session_store._lock:
            assert len(session_store.store) == 20

    def test_concurrent_updates_do_not_corrupt(self):
        sid = create_session({"counter": 0})
        barrier = threading.Barrier(10)

        def worker():
            barrier.wait()
            for _ in range(5):
                current = get_session(sid)
                if current is not None:
                    update_session(sid, "counter", current["counter"] + 1)

        threads = [threading.Thread(target=worker) for _ in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        session = get_session(sid)
        assert session is not None
        assert session["counter"] >= 1

    def test_concurrent_delete_and_get(self):
        sid = create_session({"x": 1})
        barrier = threading.Barrier(2)
        errors = []

        def reader():
            barrier.wait()
            try:
                result = get_session(sid)
            except Exception as e:
                errors.append(e)

        def deleter():
            barrier.wait()
            try:
                delete_session(sid)
            except Exception as e:
                errors.append(e)

        t1 = threading.Thread(target=reader)
        t2 = threading.Thread(target=deleter)
        t1.start()
        t2.start()
        t1.join()
        t2.join()

        assert len(errors) == 0

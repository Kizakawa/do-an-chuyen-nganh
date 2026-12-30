"""Kiểm thử các bản vá chịu tải cho phòng máy 50 sinh viên đồng thời."""

from __future__ import annotations

import threading
import time
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app import hint_worker
from app.api import auth as auth_module
from app.config import Settings
from app.heartbeat import HeartbeatThread
from app.main import create_app
from app.models import Submission, TestResult
from app.security import hash_password


def test_hint_worker_runs_parallel_threadpool_and_emits_background_heartbeat(
    monkeypatch,
) -> None:
    """Chứng minh hint_worker xử lý đồng thời nhiều luồng AI (không còn tuần tự đơn luồng)."""
    remaining = {"count": 12}
    active = {"now": 0, "peak": 0}
    lock = threading.Lock()
    heartbeats: list[tuple[str, dict]] = []
    closed = {"flag": False}
    real_sleep = time.sleep

    class FakeAdapter:
        def close(self) -> None:
            closed["flag"] = True

    class FakeHintService:
        def __init__(self, *_args: object, **_kwargs: object) -> None:
            self.adapter = FakeAdapter()

        def process_next(self) -> bool:
            with lock:
                if remaining["count"] <= 0:
                    return False
                remaining["count"] -= 1
                active["now"] += 1
                active["peak"] = max(active["peak"], active["now"])
            try:
                real_sleep(0.08)
            finally:
                with lock:
                    active["now"] -= 1
            return True

    idle_sleeps = {"n": 0}

    def fake_sleep(_seconds: float) -> None:
        idle_sleeps["n"] += 1
        if idle_sleeps["n"] >= 1:
            hint_worker._stop_requested = True

    monkeypatch.setattr(hint_worker, "HintOrchestrationService", FakeHintService)
    monkeypatch.setattr(
        hint_worker,
        "record_heartbeat",
        lambda name, details=None: heartbeats.append((name, details or {})),
    )
    monkeypatch.setattr(hint_worker.time, "sleep", fake_sleep)

    hint_worker._stop_requested = False
    started = time.perf_counter()
    try:
        hint_worker.run(once=False, idle_seconds=0.01, concurrency=6)
    finally:
        hint_worker._stop_requested = False
    elapsed = time.perf_counter() - started

    assert remaining["count"] == 0
    # 12 job x 0.08s tuần tự tốn >= 0.96s; chạy song song 6 luồng chỉ tốn ~0.16s - 0.45s
    assert active["peak"] >= 4, f"Expected parallel hint workers, peak was {active['peak']}"
    assert elapsed < 0.75, f"Hint worker took too long ({elapsed:.2f}s) -> not parallel"
    assert closed["flag"] is True
    assert heartbeats and heartbeats[0][0] == "hint"
    assert heartbeats[0][1].get("workers") == 6


def test_heartbeat_thread_keeps_firing_during_long_blocking_work() -> None:
    """Chứng minh HeartbeatThread vẫn ghi nhịp tim khi worker đang bị chặn bởi LLM/Judge0 kéo dài."""
    ticks: list[float] = []
    hb = HeartbeatThread(
        "hint",
        {"status": "running", "workers": 6},
        interval_seconds=0.5,
        record_fn=lambda _name, _details: ticks.append(time.monotonic()),
    )
    hb.start()
    try:
        time.sleep(0.75)
    finally:
        hb.stop()
    assert len(ticks) >= 2


def test_login_releases_db_session_before_running_scrypt_and_handles_classroom_nat(
    monkeypatch,
) -> None:
    """Kiểm chứng 2 bản vá đăng nhập 50 SV:
    1. Phiên DB đã đóng TRƯỚC khi gọi verify_password (scrypt).
    2. 35 SV khác nhau cùng NAT IP gõ sai 1 lần không khóa SV thứ 36, nhưng 1 tài khoản sai 5 lần vẫn bị khóa 429.
    """
    valid_hash = hash_password("ClassroomPass2026!")
    students = {
        f"sv{i:02d}": SimpleNamespace(
            id=i,
            login_name=f"sv{i:02d}",
            password_hash=valid_hash,
            is_active=True,
            session_version=0,
        )
        for i in range(1, 51)
    }

    session_state = {"open": False}
    db_was_open_during_scrypt: list[bool] = []

    class FakeSessionCtx:
        def __enter__(self):
            session_state["open"] = True
            return self

        def __exit__(self, *_exc):
            session_state["open"] = False

        def scalar(self, query):
            # Lấy login_name từ tham số truy vấn SQLAlchemy
            compiled = query.compile()
            params = list(compiled.params.values())
            login_val = str(params[0]) if params else ""
            return students.get(login_val)

    real_verify = auth_module.verify_password

    def tracked_verify(password: str, encoded: str | None) -> bool:
        db_was_open_during_scrypt.append(session_state["open"])
        return real_verify(password, encoded)

    monkeypatch.setattr(auth_module, "SessionLocal", lambda: FakeSessionCtx())
    monkeypatch.setattr(auth_module, "verify_password", tracked_verify)

    settings = Settings(
        _env_file=None,
        auth_mode="session",
        auth_session_secret="s" * 48,
        auth_cookie_secure=False,
        auth_login_max_attempts=5,
        auth_login_ip_max_attempts=150,
    )
    monkeypatch.setattr(auth_module, "get_settings", lambda: settings)

    app = create_app(settings)
    with TestClient(app) as client:
        # 1) 35 SV khác nhau từ cùng 1 NAT IP gõ nhầm 1 lần (vượt ngưỡng cũ 30)
        for i in range(1, 36):
            r = client.post(
                "/api/auth/login",
                json={"login_name": f"sv{i:02d}", "password": "WrongPassword123!"},
            )
            assert r.status_code == 401

        # SV thứ 36 từ cùng NAT IP gõ ĐÚNG mật khẩu vẫn đăng nhập bình thường (200 OK!)
        ok_resp = client.post(
            "/api/auth/login",
            json={"login_name": "sv36", "password": "ClassroomPass2026!"},
        )
        assert ok_resp.status_code == 200
        assert ok_resp.json()["login_name"] == "sv36"

        # 2) Nhưng 1 tài khoản cụ thể (sv40) gõ sai 5 lần liên tiếp vẫn bị khóa 429 ngay ở lần thứ 6
        for _ in range(5):
            r = client.post(
                "/api/auth/login",
                json={"login_name": "sv40", "password": "WrongPassword123!"},
            )
            assert r.status_code == 401
        blocked = client.post(
            "/api/auth/login",
            json={"login_name": "sv40", "password": "ClassroomPass2026!"},
        )
        assert blocked.status_code == 429
        assert blocked.json()["detail"] == "login_rate_limited"

    # 3) Mọi lần chạy scrypt đều thực thi SAU khi DB session đã đóng hoàn toàn
    assert db_was_open_during_scrypt
    assert all(was_open is False for was_open in db_was_open_during_scrypt)


def test_classroom_composite_indexes_and_pyodide_csp_config() -> None:
    sub_indexes = {idx.name for idx in Submission.__table__.indexes}
    tr_indexes = {idx.name for idx in TestResult.__table__.indexes}
    assert "ix_submission_student_problem" in sub_indexes
    assert "ix_test_result_run_status" in tr_indexes

    lan_settings = Settings(
        _env_file=None,
        pyodide_index_url="https://lab.example.edu/static/pyodide/",
    )
    app = create_app(lan_settings)
    with TestClient(app) as client:
        resp = client.get("/health")
        assert resp.status_code == 200
        csp = resp.headers["content-security-policy"]
        assert "https://lab.example.edu/static/pyodide/" in csp

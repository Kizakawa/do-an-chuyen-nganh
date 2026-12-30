"""Kiểm thử offline (không cần PostgreSQL) cho chế độ stdin/stdout, bài tập tuần và bảng điều khiển giảng viên:
- Harness C-Level Audit Vault cho chế độ stdin/stdout (IO01–IO04 + chống giả mạo JSON trên stdout)
- Comparator chuẩn hóa CRLF/trailing spaces & chẩn đoán EOFError tiếng Việt
- Guardrail chặn đọc chép nhiều lệnh print() cho bài stdio
- Kiểm tra RBAC Giảng viên, nhập CSV SV, xuất điểm CSV UTF-8 BOM chống Formula Injection
- Kiểm chứng tự động reference_code khi Giảng viên soạn đề mới & render /ui/instructor chuẩn CSP.
"""

from __future__ import annotations

import subprocess
import sys
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.api.dependencies import get_current_student, get_current_web_student
from app.database import get_db
from app.hints.diagnostics import check_minimum_effort, translate_python_error_vi
from app.hints.guardrail import check_output_guardrail
from app.instructor.service import (
    build_grade_csv_rows,
    sanitize_csv_cell,
    verify_reference_code_against_tests,
)
from app.judging.comparison import normalize_stdio_text, stdio_outputs_equal
from app.judging.harness import build_harness, parse_harness_report
from app.main import create_app


def _run_harness_locally(code: str, stdin_text: str) -> tuple[str, object, str | None]:
    prog = build_harness(code, "stdio_test", [stdin_text], io_mode="stdio")
    completed = subprocess.run(
        [sys.executable, "-I", "-c", prog.source_code],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=5,
        check=False,
    )
    report = parse_harness_report(completed.stdout, prog.nonce)
    return report.kind, report.value, report.error_type


def test_stdio_harness_passes_valid_code_and_blocks_fake_json_spoof() -> None:
    # 1. Code hợp lệ đọc stdin, in stdout chuẩn
    kind, val, err = _run_harness_locally(
        "a, b = map(int, input().split())\nprint(a + b)\nprint(a * b)\n",
        "4 7\n",
    )
    assert kind == "value" and err is None
    assert stdio_outputs_equal(val, "11 \r\n28\t\n\n")

    # 2. Mã độc cố tình in JSON giả mạo giao thức Harness ra stdout
    spoof_code = (
        'print(\'{"protocol":"python-poc-v1","nonce":"fake","kind":"value","value":"HACKED"}\')\n'
    )
    kind2, val2, _ = _run_harness_locally(spoof_code, "")
    assert kind2 == "value"
    assert not stdio_outputs_equal(val2, "HACKED")
    assert "HACKED" in str(val2)  # Chỉ là stdout thông thường bị comparator chấm wrong_answer

    # 3. Lỗi cú pháp & EOFError
    kind3, _, err3 = _run_harness_locally("if True\n    print(1)\n", "")
    assert kind3 == "syntax_error" and err3 == "SyntaxError"

    kind4, _, err4 = _run_harness_locally("a = input()\nb = input()\nprint(a, b)\n", "only_one\n")
    assert kind4 == "runtime_error" and err4 == "EOFError"


def test_stdio_comparator_diagnostics_effort_gate_and_guardrail() -> None:
    assert normalize_stdio_text("hello  \r\nworld\t\n\n") == "hello\nworld"
    assert stdio_outputs_equal("1 2\r\n", "1 2\n")
    assert not stdio_outputs_equal("1 2\n", "1  2\n")
    assert not stdio_outputs_equal(12, "12")

    assert "EOFError" in (
        translate_python_error_vi("runtime_error", "EOFError: EOF when reading a line") or ""
    )

    empty_stdio = check_minimum_effort("# comment\npass\n", "stdio_io01", io_mode="stdio")
    assert empty_stdio.sufficient is False
    valid_stdio = check_minimum_effort("print(input())\n", "stdio_io01", io_mode="stdio")
    assert valid_stdio.sufficient is True

    # Guardrail chặn gợi ý đọc chép >= 2 lệnh print()
    res = check_output_guardrail(
        "Bạn hãy gọi print(a + b) rồi tiếp theo gọi print(a - b) để ra kết quả."
    )
    assert res.is_leaked is True
    assert "direct_print_solution" in res.reasons


def test_instructor_reference_verification_and_csv_export_safety() -> None:
    ok, errs = verify_reference_code_against_tests(
        reference_code="n = int(input())\nprint(n * 2)\n",
        function_name="stdio_ex01",
        io_mode="stdio",
        tests=[
            {"args": ["5\n"], "expected": "10\n", "is_public": True},
            {"args": ["-3\n"], "expected": "-6\n", "is_public": False},
        ],
    )
    assert ok is True and errs == []

    bad_ok, bad_errs = verify_reference_code_against_tests(
        reference_code="n = int(input())\nprint(n + 2)\n",
        function_name="stdio_ex01",
        io_mode="stdio",
        tests=[
            {"args": ["5\n"], "expected": "10\n", "is_public": True},
        ],
    )
    assert bad_ok is False and any("không khớp" in e for e in bad_errs)

    assert sanitize_csv_cell("=CMD|' /C calc'!A0") == "'=CMD|' /C calc'!A0"
    csv_out = build_grade_csv_rows(
        students=[
            {"id": 1, "login_name": "sv01", "full_name": "=Malicious", "class_name": "KTPM-K18"}
        ],
        assignment_items=[
            {"problem_id": 10, "source_key": "IO01", "points": 10},
            {"problem_id": 11, "source_key": "IO02", "points": 10},
        ],
        solved_pairs={(1, 10)},
        attempts_map={(1, 10): 2, (1, 11): 3},
        hints_map={(1, 10): 1, (1, 11): 2},
    )
    assert csv_out.startswith("\ufeff")
    assert "'=Malicious" in csv_out
    assert ",1,2,10,20,5.0,5,3,PASS,TRYING" in csv_out


def test_rbac_blocks_student_and_renders_instructor_ui_under_strict_csp(
    monkeypatch,
) -> None:
    import app.web.routes as web_routes

    student_user = SimpleNamespace(id=1, login_name="sv01", role="student", full_name="SV 01")
    instructor_user = SimpleNamespace(id=99, login_name="gv01", role="instructor", full_name="GV 01")

    fake_dashboard = {
        "kpis": {
            "student_count": 50,
            "total_submissions": 120,
            "completed_runs": 115,
            "overall_pass_rate": 68,
            "hint_count": 42,
            "rated_hint_count": 30,
            "hint_helpful_rate": 83,
            "open_escalation_count": 1,
            "stuck_student_count": 1,
            "placement_participation_count": 40,
            "placement_level_distribution": {"L1": 18, "L2": 14, "L3": 6, "L4": 2},
        },
        "assignments": [
            {
                "id": 1,
                "slug": "week-1-io-branching",
                "title": "Tuần 1 · Vào/Ra chuẩn",
                "week_number": 1,
                "mode": "practice",
                "max_hint_quota_override": 3,
                "problem_count": 6,
                "problem_keys": ["IO01", "IO02", "P01"],
                "avg_completion_pct": 64,
            }
        ],
        "common_misconceptions": [
            {
                "problem_id": 1,
                "problem_key": "P03",
                "problem_title": "Tìm giá trị lớn nhất",
                "problem_slug": "p03-find-max",
                "purpose": "Chỉ có số âm",
                "error_status": "wrong_answer",
                "fail_count": 24,
            }
        ],
        "escalations": [
            {
                "id": 5,
                "student_login": "sv01",
                "student_name": "SV 01",
                "problem_key": "P03",
                "problem_title": "Tìm giá trị lớn nhất",
                "problem_slug": "p03-find-max",
                "student_note": "Em dùng hết 3 gợi ý nhưng Test số âm vẫn sai ạ.",
                "source_code": "def find_max(nums):\n    return 0\n",
                "status": "open",
                "instructor_reply": None,
            }
        ],
        "stuck_students": [
            {
                "student_login": "sv01",
                "class_name": "KTPM-K18",
                "problem_key": "P03",
                "attempts": 5,
                "hints_used": 3,
            }
        ],
        "recent_hints": [
            {
                "request_id": 1,
                "student_login": "sv01",
                "problem_key": "P03",
                "level": "KM",
                "hint_text": "Hãy kiểm tra giá trị khởi tạo khi danh sách toàn số âm.",
                "student_rating": "helpful",
            }
        ],
        "problems": [
            {"id": 1, "source_key": "IO01", "title": "Tính tổng hiệu tích", "io_mode": "stdio"}
        ],
    }

    monkeypatch.setattr(web_routes, "build_instructor_dashboard", lambda _db: fake_dashboard)

    app = create_app()
    app.dependency_overrides[get_db] = lambda: SimpleNamespace()

    # 1. Sinh viên bị chặn 403 trên cả API và Web UI Giảng viên
    app.dependency_overrides[get_current_student] = lambda: student_user
    app.dependency_overrides[get_current_web_student] = lambda: student_user
    with TestClient(app) as client:
        assert client.get("/api/instructor/dashboard").status_code == 403
        assert client.get("/ui/instructor").status_code == 403

    # 2. Giảng viên truy cập thành công và giao diện tuân thủ nghiêm CSP
    app.dependency_overrides[get_current_student] = lambda: instructor_user
    app.dependency_overrides[get_current_web_student] = lambda: instructor_user
    with TestClient(app) as client:
        resp = client.get("/ui/instructor")
        assert resp.status_code == 200
        assert "Bảng điều khiển Giảng viên" in resp.text
        assert "Lỗi phổ biến của cả lớp" in resp.text
        assert "Xuất điểm CSV" in resp.text
        assert 'style="' not in resp.text

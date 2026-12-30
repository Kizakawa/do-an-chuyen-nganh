"""Dịch vụ quản trị lớp học cho Giảng viên: phân tích lỗi phổ biến, hỗ trợ SV, giao bài, soạn đề & CSV."""

from __future__ import annotations

import csv
from datetime import UTC, datetime
import io
import re
import subprocess
import sys
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.api.schemas import (
    AssignmentCreateRequest,
    AssignmentPolicyUpdateRequest,
    InstructorProblemCreateRequest,
)
from app.judging.comparison import stdio_outputs_equal, values_equal
from app.judging.harness import HarnessProtocolError, build_harness, parse_harness_report
from app.learning.curriculum import LEVEL_ORDER, TOPIC_DEFINITIONS
from app.models import (
    Assignment,
    AssignmentProblem,
    GradingRun,
    HelpEscalation,
    HelpQuota,
    HintRequest,
    PlacementAttempt,
    Problem,
    Student,
    Submission,
    TestCase,
    TestResult,
)
from app.security import hash_password


VALID_LOGIN_RE = re.compile(r"^[a-zA-Z0-9_-]{2,32}$")
VALID_FUNC_NAME_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]*$")


def sanitize_csv_cell(value: object) -> str:
    """Chống CSV Formula Injection khi mở bằng Microsoft Excel."""
    text = "" if value is None else str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return f"'{text}"
    return text


def verify_reference_code_against_tests(
    *,
    reference_code: str,
    function_name: str,
    io_mode: str,
    tests: list[dict[str, Any]],
) -> tuple[bool, list[str]]:
    """Chạy kiểm chứng reference_code trên từng ca kiểm thử trong subprocess cô lập trước khi lưu đề."""
    errors: list[str] = []
    if not tests:
        return False, ["Bài tập phải có ít nhất 1 ca kiểm thử."]
    if not any(bool(t.get("is_public")) for t in tests):
        return False, ["Bài tập phải có ít nhất 1 ca kiểm thử công khai (is_public=true)."]

    if io_mode == "function" and not VALID_FUNC_NAME_RE.match(function_name):
        return False, [f"Tên hàm `{function_name}` không hợp lệ."]

    try:
        compile(reference_code, "<instructor_reference>", "exec")
    except SyntaxError as exc:
        return False, [f"Lời giải tham chiếu bị lỗi cú pháp: {exc}"]

    for idx, test in enumerate(tests, start=1):
        args = test.get("args")
        expected = test.get("expected")
        if not isinstance(args, list):
            errors.append(f"Test {idx}: trường `args` phải là mảng JSON.")
            continue
        program = build_harness(
            reference_code,
            function_name,
            args,
            io_mode=io_mode,
        )
        try:
            completed = subprocess.run(
                [sys.executable, "-I", "-c", program.source_code],
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=5,
                check=False,
            )
            report = parse_harness_report(completed.stdout, program.nonce)
        except subprocess.TimeoutExpired:
            errors.append(f"Test {idx}: Lời giải tham chiếu chạy quá thời gian (TLE 5s).")
            continue
        except HarnessProtocolError as exc:
            errors.append(f"Test {idx}: Lỗi giao thức harness ({exc}).")
            continue

        if report.kind != "value":
            errors.append(
                f"Test {idx}: Lời giải tham chiếu lỗi ({report.error_type}: {report.message})."
            )
            continue

        matched = (
            stdio_outputs_equal(report.value, expected)
            if io_mode == "stdio"
            else values_equal(report.value, expected)
        )
        if not matched:
            errors.append(
                f"Test {idx}: Kết quả không khớp (mong đợi={expected!r}, thực tế={report.value!r})."
            )

    return len(errors) == 0, errors


def build_instructor_dashboard(db: Session) -> dict[str, Any]:
    """Tổng hợp dữ liệu thời gian thực cho Giảng viên (Just-in-Time Teaching)."""
    students = list(
        db.scalars(
            select(Student)
            .where(Student.role == "student")
            .order_by(Student.class_name.asc(), Student.login_name.asc())
        )
    )
    student_ids = [s.id for s in students]
    student_map = {s.id: s for s in students}
    student_count = len(students)

    problems = list(
        db.scalars(select(Problem).order_by(Problem.curriculum_order, Problem.source_key))
    )
    problem_map = {p.id: p for p in problems}

    total_submissions = int(
        db.scalar(
            select(func.count(Submission.id)).where(
                Submission.student_id.in_(student_ids) if student_ids else False
            )
        )
        or 0
    )
    completed_runs = int(
        db.scalar(
            select(func.count(GradingRun.id))
            .join(Submission, Submission.id == GradingRun.submission_id)
            .where(
                Submission.student_id.in_(student_ids) if student_ids else False,
                GradingRun.status == "completed",
            )
        )
        or 0
    )
    passed_runs = int(
        db.scalar(
            select(func.count(GradingRun.id))
            .join(Submission, Submission.id == GradingRun.submission_id)
            .where(
                Submission.student_id.in_(student_ids) if student_ids else False,
                GradingRun.status == "completed",
                GradingRun.all_passed.is_(True),
            )
        )
        or 0
    )
    overall_pass_rate = round((passed_runs / completed_runs) * 100) if completed_runs else 0

    hint_rows = list(
        db.scalars(
            select(HintRequest)
            .where(
                HintRequest.status == "succeeded",
                HintRequest.student_id.in_(student_ids) if student_ids else False,
            )
            .order_by(HintRequest.created_at.desc(), HintRequest.id.desc())
        )
    )
    hint_count = len(hint_rows)
    rated_hints = [h for h in hint_rows if h.student_rating in {"helpful", "unhelpful"}]
    helpful_hints = [h for h in rated_hints if h.student_rating == "helpful"]
    hint_helpful_rate = (
        round((len(helpful_hints) / len(rated_hints)) * 100) if rated_hints else None
    )

    # Khảo sát đầu kỳ của lớp
    placement_rows = list(
        db.scalars(
            select(PlacementAttempt)
            .where(PlacementAttempt.student_id.in_(student_ids) if student_ids else False)
            .order_by(PlacementAttempt.created_at.desc(), PlacementAttempt.id.desc())
        )
    )
    latest_placement_by_student: dict[int, PlacementAttempt] = {}
    for row in placement_rows:
        latest_placement_by_student.setdefault(row.student_id, row)

    placement_level_distribution = {lvl: 0 for lvl in LEVEL_ORDER}
    for row in latest_placement_by_student.values():
        if row.assessed_level in placement_level_distribution:
            placement_level_distribution[row.assessed_level] += 1

    # Lỗi phổ biến của lớp (Top 8 test case purpose bị trượt nhiều nhất)
    misconception_rows = db.execute(
        select(
            TestResult.problem_id,
            TestCase.purpose,
            TestResult.status,
            func.count(TestResult.id).label("fail_count"),
        )
        .join(
            TestCase,
            (TestCase.id == TestResult.test_case_id)
            & (TestCase.problem_id == TestResult.problem_id)
            & (TestCase.test_version == TestResult.test_version),
        )
        .join(GradingRun, GradingRun.id == TestResult.grading_run_id)
        .join(Submission, Submission.id == GradingRun.submission_id)
        .where(
            Submission.student_id.in_(student_ids) if student_ids else False,
            TestResult.status.in_(
                ["wrong_answer", "syntax_error", "runtime_error", "time_limit_exceeded"]
            ),
        )
        .group_by(TestResult.problem_id, TestCase.purpose, TestResult.status)
        .order_by(func.count(TestResult.id).desc())
        .limit(8)
    ).all()
    common_misconceptions = [
        {
            "problem_id": pid,
            "problem_key": problem_map[pid].source_key if pid in problem_map else f"#{pid}",
            "problem_title": problem_map[pid].title if pid in problem_map else "",
            "problem_slug": problem_map[pid].slug if pid in problem_map else "",
            "purpose": purpose,
            "error_status": status_val,
            "fail_count": int(fail_cnt),
        }
        for pid, purpose, status_val, fail_cnt in misconception_rows
    ]

    # Bài tập theo tuần & tỷ lệ hoàn thành của lớp
    assignments = list(
        db.scalars(
            select(Assignment).order_by(Assignment.week_number.asc(), Assignment.id.asc())
        )
    )
    a_items_all = (
        list(
            db.scalars(
                select(AssignmentProblem)
                .where(AssignmentProblem.assignment_id.in_([a.id for a in assignments]))
                .order_by(AssignmentProblem.order_index.asc())
            )
        )
        if assignments
        else []
    )
    items_by_a: dict[int, list[AssignmentProblem]] = {}
    for item in a_items_all:
        items_by_a.setdefault(item.assignment_id, []).append(item)

    solved_pairs = set(
        db.execute(
            select(Submission.student_id, GradingRun.problem_id)
            .join(GradingRun, GradingRun.submission_id == Submission.id)
            .where(
                Submission.student_id.in_(student_ids) if student_ids else False,
                GradingRun.status == "completed",
                GradingRun.all_passed.is_(True),
            )
            .distinct()
        ).all()
    )

    assignment_views: list[dict[str, Any]] = []
    for a in assignments:
        linked = items_by_a.get(a.id, [])
        p_ids = [item.problem_id for item in linked]
        total_possible = student_count * len(p_ids)
        total_solved_pairs = sum(
            1 for sid in student_ids for pid in p_ids if (sid, pid) in solved_pairs
        )
        avg_completion_pct = (
            round((total_solved_pairs / total_possible) * 100) if total_possible else 0
        )
        assignment_views.append(
            {
                "id": a.id,
                "slug": a.slug,
                "title": a.title,
                "description": a.description,
                "week_number": a.week_number,
                "mode": a.mode,
                "max_hint_quota_override": a.max_hint_quota_override,
                "cooldown_seconds_override": a.cooldown_seconds_override,
                "due_at": a.due_at.isoformat() if a.due_at else None,
                "resource_url": a.resource_url,
                "is_published": a.is_published,
                "problem_count": len(p_ids),
                "problem_keys": [
                    problem_map[pid].source_key for pid in p_ids if pid in problem_map
                ],
                "avg_completion_pct": avg_completion_pct,
            }
        )

    # Yêu cầu hỗ trợ trực tiếp từ sinh viên (Escalations)
    esc_rows = list(
        db.scalars(
            select(HelpEscalation)
            .order_by(
                HelpEscalation.status.asc(),  # 'open' trước 'resolved'
                HelpEscalation.created_at.desc(),
                HelpEscalation.id.desc(),
            )
            .limit(30)
        )
    )
    sub_ids_for_esc = [e.submission_id for e in esc_rows if e.submission_id is not None]
    sub_map = (
        {
            s.id: s
            for s in db.scalars(
                select(Submission).where(Submission.id.in_(sub_ids_for_esc))
            )
        }
        if sub_ids_for_esc
        else {}
    )
    escalations = [
        {
            "id": e.id,
            "student_login": student_map[e.student_id].login_name if e.student_id in student_map else f"#{e.student_id}",
            "student_name": student_map[e.student_id].full_name if e.student_id in student_map else "",
            "problem_key": problem_map[e.problem_id].source_key if e.problem_id in problem_map else "",
            "problem_title": problem_map[e.problem_id].title if e.problem_id in problem_map else "",
            "problem_slug": problem_map[e.problem_id].slug if e.problem_id in problem_map else "",
            "student_note": e.student_note,
            "source_code": sub_map[e.submission_id].source_code if e.submission_id in sub_map else None,
            "status": e.status,
            "instructor_reply": e.instructor_reply,
            "created_at": e.created_at.isoformat() if e.created_at else None,
            "resolved_at": e.resolved_at.isoformat() if e.resolved_at else None,
        }
        for e in esc_rows
    ]
    open_escalation_count = sum(1 for e in esc_rows if e.status == "open")

    # Sinh viên đang bế tắc (dùng >= 3 gợi ý hoặc nộp >= 4 lần mà chưa đạt bài đó)
    sub_pair_rows = db.execute(
        select(Submission.student_id, Submission.problem_id, func.count(Submission.id))
        .where(Submission.student_id.in_(student_ids) if student_ids else False)
        .group_by(Submission.student_id, Submission.problem_id)
    ).all()
    sub_counts_map = {(sid, pid): int(cnt) for sid, pid, cnt in sub_pair_rows}

    quota_pair_rows = db.execute(
        select(HelpQuota.student_id, HelpQuota.problem_id, HelpQuota.used_count).where(
            HelpQuota.student_id.in_(student_ids) if student_ids else False
        )
    ).all()
    quota_counts_map = {(sid, pid): int(used) for sid, pid, used in quota_pair_rows}

    stuck_students: list[dict[str, Any]] = []
    candidate_pairs = set(sub_counts_map.keys()) | set(quota_counts_map.keys())
    for sid, pid in candidate_pairs:
        if (sid, pid) in solved_pairs:
            continue
        subs = sub_counts_map.get((sid, pid), 0)
        hints = quota_counts_map.get((sid, pid), 0)
        if hints >= 3 or subs >= 4:
            stu = student_map.get(sid)
            prob = problem_map.get(pid)
            if stu is None or prob is None:
                continue
            stuck_students.append(
                {
                    "student_login": stu.login_name,
                    "student_name": stu.full_name,
                    "class_name": stu.class_name,
                    "problem_key": prob.source_key,
                    "problem_title": prob.title,
                    "problem_slug": prob.slug,
                    "attempts": subs,
                    "hints_used": hints,
                }
            )
    stuck_students.sort(key=lambda row: (-row["hints_used"], -row["attempts"]))
    stuck_students = stuck_students[:20]

    # Nhật ký gợi ý AI gần nhất
    recent_hints = [
        {
            "request_id": h.id,
            "student_login": student_map[h.student_id].login_name if h.student_id in student_map else f"#{h.student_id}",
            "problem_key": problem_map[h.problem_id].source_key if h.problem_id in problem_map else "",
            "problem_title": problem_map[h.problem_id].title if h.problem_id in problem_map else "",
            "level": h.level,
            "model_id": h.model_id,
            "hint_text": h.hint_text or "",
            "student_rating": h.student_rating,
            "student_feedback": h.student_feedback,
            "created_at": h.created_at.isoformat() if h.created_at else None,
        }
        for h in hint_rows[:25]
    ]

    return {
        "kpis": {
            "student_count": student_count,
            "total_submissions": total_submissions,
            "completed_runs": completed_runs,
            "overall_pass_rate": overall_pass_rate,
            "hint_count": hint_count,
            "rated_hint_count": len(rated_hints),
            "hint_helpful_rate": hint_helpful_rate,
            "open_escalation_count": open_escalation_count,
            "stuck_student_count": len(stuck_students),
            "placement_participation_count": len(latest_placement_by_student),
            "placement_level_distribution": placement_level_distribution,
        },
        "assignments": assignment_views,
        "common_misconceptions": common_misconceptions,
        "escalations": escalations,
        "stuck_students": stuck_students,
        "recent_hints": recent_hints,
        "problems": [
            {
                "id": p.id,
                "source_key": p.source_key,
                "slug": p.slug,
                "title": p.title,
                "difficulty_level": p.difficulty_level,
                "exercise_type": p.exercise_type,
                "io_mode": p.io_mode,
            }
            for p in problems
        ],
    }


def import_students_csv(db: Session, csv_text: str) -> dict[str, Any]:
    """Nhập danh sách sinh viên từ CSV (login_name,full_name,class_name,password)."""
    cleaned = csv_text.lstrip("\ufeff").strip()
    if not cleaned:
        return {"created_or_updated": 0, "errors": ["Nội dung CSV trống."]}

    reader = csv.DictReader(io.StringIO(cleaned))
    if not reader.fieldnames or "login_name" not in [f.strip() for f in reader.fieldnames if f]:
        return {
            "created_or_updated": 0,
            "errors": ["CSV phải có dòng tiêu đề chứa tối thiểu cột `login_name`."],
        }

    imported = 0
    errors: list[str] = []

    for row_num, raw_row in enumerate(reader, start=2):
        row = {(k.strip() if k else ""): (v.strip() if v else "") for k, v in raw_row.items()}
        login_name = row.get("login_name", "")
        if not login_name or not VALID_LOGIN_RE.match(login_name):
            errors.append(
                f"Dòng {row_num}: login_name `{login_name}` không hợp lệ (2–32 ký tự chữ/số/_/-)."
            )
            continue

        full_name = row.get("full_name", "")[:150]
        class_name = (row.get("class_name", "") or "KTPM-K18")[:80]
        raw_password = row.get("password", "")
        pw_hash: str | None = None
        if raw_password:
            if len(raw_password) < 12:
                errors.append(
                    f"Dòng {row_num} ({login_name}): mật khẩu phải có tối thiểu 12 ký tự."
                )
                continue
            pw_hash = hash_password(raw_password)

        values: dict[str, Any] = {
            "login_name": login_name,
            "full_name": full_name,
            "class_name": class_name,
            "role": "student",
            "is_active": True,
        }
        update_set: dict[str, Any] = {
            "full_name": full_name,
            "class_name": class_name,
            "is_active": True,
        }
        if pw_hash is not None:
            values["password_hash"] = pw_hash
            update_set["password_hash"] = pw_hash

        stmt = insert(Student).values(**values)
        db.execute(
            stmt.on_conflict_do_update(
                index_elements=[Student.login_name],
                set_=update_set,
            )
        )
        imported += 1

    db.commit()
    return {"created_or_updated": imported, "errors": errors}


def create_assignment(
    db: Session, payload: AssignmentCreateRequest, *, created_by_id: int
) -> Assignment:
    existing = db.scalar(select(Assignment.id).where(Assignment.slug == payload.slug))
    if existing is not None:
        raise ValueError("assignment_slug_exists")

    quota_override = payload.max_hint_quota_override
    if payload.mode == "exam" and quota_override is None:
        quota_override = 0

    assignment = Assignment(
        slug=payload.slug,
        title=payload.title.strip(),
        description=payload.description.strip(),
        week_number=payload.week_number,
        mode=payload.mode,
        max_hint_quota_override=quota_override,
        cooldown_seconds_override=payload.cooldown_seconds_override,
        due_at=payload.due_at,
        resource_url=(payload.resource_url.strip() if payload.resource_url else None) or None,
        is_published=payload.is_published,
        created_by_id=created_by_id,
    )
    db.add(assignment)
    db.flush()

    seen_pids: set[int] = set()
    for order_idx, item in enumerate(payload.items, start=1):
        if item.problem_id in seen_pids:
            continue
        if db.get(Problem, item.problem_id) is None:
            raise ValueError(f"problem_not_found:{item.problem_id}")
        seen_pids.add(item.problem_id)
        db.add(
            AssignmentProblem(
                assignment_id=assignment.id,
                problem_id=item.problem_id,
                order_index=order_idx,
                points=item.points,
            )
        )
    db.commit()
    db.refresh(assignment)
    return assignment


def update_assignment_policy(
    db: Session, assignment_id: int, payload: AssignmentPolicyUpdateRequest
) -> Assignment | None:
    assignment = db.get(Assignment, assignment_id)
    if assignment is None:
        return None
    if payload.mode is not None:
        assignment.mode = payload.mode
        if payload.mode == "exam" and payload.max_hint_quota_override is None:
            assignment.max_hint_quota_override = 0
        elif payload.mode == "practice" and assignment.max_hint_quota_override == 0 and payload.max_hint_quota_override is None:
            assignment.max_hint_quota_override = 3
    if payload.max_hint_quota_override is not None:
        assignment.max_hint_quota_override = payload.max_hint_quota_override
    if payload.cooldown_seconds_override is not None:
        assignment.cooldown_seconds_override = payload.cooldown_seconds_override
    if payload.is_published is not None:
        assignment.is_published = payload.is_published
    if payload.due_at is not None:
        assignment.due_at = payload.due_at
    if payload.resource_url is not None:
        assignment.resource_url = payload.resource_url.strip() or None
    db.commit()
    db.refresh(assignment)
    return assignment


def validate_and_create_problem(
    db: Session, payload: InstructorProblemCreateRequest
) -> Problem:
    if payload.topic_slug not in TOPIC_DEFINITIONS:
        raise ValueError("invalid_topic_slug")
    existing_slug = db.scalar(select(Problem.id).where(Problem.slug == payload.slug))
    if existing_slug is not None:
        raise ValueError("problem_slug_exists")
    existing_key = db.scalar(
        select(Problem.id).where(
            Problem.source_key == payload.source_key, Problem.version == 1
        )
    )
    if existing_key is not None:
        raise ValueError("problem_source_key_exists")

    tests_payload = [t.model_dump() for t in payload.tests]
    func_name = (
        payload.function_name.strip()
        if payload.io_mode == "function"
        else f"stdio_{payload.source_key.lower()}"
    )
    sig = (
        payload.function_signature.strip()
        if payload.io_mode == "function"
        else "stdin (input) -> stdout (print)"
    )

    ok, errors = verify_reference_code_against_tests(
        reference_code=payload.reference_code,
        function_name=func_name,
        io_mode=payload.io_mode,
        tests=tests_payload,
    )
    if not ok:
        raise ValueError("reference_verification_failed:" + " | ".join(errors))

    problem = Problem(
        slug=payload.slug,
        source_name="instructor_authored",
        source_key=payload.source_key,
        version=1,
        test_version=1,
        title=payload.title.strip(),
        statement=payload.statement.strip(),
        function_name=func_name,
        function_signature=sig,
        constraints_text=payload.constraints_text.strip(),
        reference_code=payload.reference_code.strip() + "\n",
        is_published=True,
        difficulty_level=payload.difficulty_level,
        exercise_type=payload.exercise_type,
        io_mode=payload.io_mode,
        topic_slug=payload.topic_slug,
        bloom_level="apply",
        xp_reward=payload.xp_reward,
        estimated_minutes=payload.estimated_minutes,
        curriculum_order=400,
        lesson_summary=payload.lesson_summary.strip(),
        starter_code=(payload.starter_code.strip() + "\n") if payload.starter_code else None,
        exercise_config={"concept_tags": [payload.io_mode, payload.topic_slug]},
        max_hint_quota_override=payload.max_hint_quota_override,
        external_resource_url=(
            payload.external_resource_url.strip() if payload.external_resource_url else None
        )
        or None,
    )
    db.add(problem)
    db.flush()

    for idx, t in enumerate(payload.tests, start=1):
        db.add(
            TestCase(
                problem_id=problem.id,
                test_version=1,
                test_index=idx,
                arguments_json=t.args,
                expected_json=t.expected,
                is_public=t.is_public,
                purpose=t.purpose.strip() or f"Test {idx}",
            )
        )
    db.commit()
    db.refresh(problem)
    return problem


def resolve_escalation(
    db: Session,
    escalation_id: int,
    *,
    instructor_id: int,
    reply_text: str,
) -> HelpEscalation | None:
    record = db.get(HelpEscalation, escalation_id)
    if record is None:
        return None
    record.instructor_reply = reply_text.strip()[:2000]
    record.status = "resolved"
    record.resolved_by_id = instructor_id
    record.resolved_at = datetime.now(UTC)
    db.commit()
    db.refresh(record)
    return record


def build_grade_csv_rows(
    *,
    students: list[dict[str, Any]],
    assignment_items: list[dict[str, Any]],
    solved_pairs: set[tuple[int, int]],
    attempts_map: dict[tuple[int, int], int],
    hints_map: dict[tuple[int, int], int],
) -> str:
    """Hàm thuần xuất CSV UTF-8 BOM (mở thẳng bằng Excel) và chống Formula Injection."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    headers = [
        "login_name",
        "full_name",
        "class_name",
        "solved_count",
        "total_problems",
        "earned_points",
        "max_points",
        "score_10",
        "total_attempts",
        "total_hints_used",
    ]
    for item in assignment_items:
        headers.append(f"{item['source_key']}_status")
    writer.writerow(headers)

    max_points = sum(int(item["points"]) for item in assignment_items)
    total_probs = len(assignment_items)

    for stu in students:
        sid = int(stu["id"])
        solved_cnt = 0
        earned = 0
        total_attempts = 0
        total_hints = 0
        per_problem: list[str] = []
        for item in assignment_items:
            pid = int(item["problem_id"])
            is_solved = (sid, pid) in solved_pairs
            att = attempts_map.get((sid, pid), 0)
            hnt = hints_map.get((sid, pid), 0)
            total_attempts += att
            total_hints += hnt
            if is_solved:
                solved_cnt += 1
                earned += int(item["points"])
                per_problem.append("PASS")
            elif att > 0:
                per_problem.append("TRYING")
            else:
                per_problem.append("")

        score_10 = round((earned / max_points) * 10, 2) if max_points else 0.0
        writer.writerow(
            [
                sanitize_csv_cell(stu["login_name"]),
                sanitize_csv_cell(stu.get("full_name", "")),
                sanitize_csv_cell(stu.get("class_name", "")),
                solved_cnt,
                total_probs,
                earned,
                max_points,
                score_10,
                total_attempts,
                total_hints,
                *per_problem,
            ]
        )

    return "\ufeff" + buf.getvalue()


def export_assignment_grades_csv(db: Session, assignment_id: int) -> tuple[str, str] | None:
    assignment = db.get(Assignment, assignment_id)
    if assignment is None:
        return None
    linked = list(
        db.scalars(
            select(AssignmentProblem)
            .where(AssignmentProblem.assignment_id == assignment_id)
            .order_by(AssignmentProblem.order_index.asc())
        )
    )
    p_ids = [item.problem_id for item in linked]
    problems_map = (
        {p.id: p for p in db.scalars(select(Problem).where(Problem.id.in_(p_ids)))}
        if p_ids
        else {}
    )
    assignment_items = [
        {
            "problem_id": item.problem_id,
            "source_key": problems_map[item.problem_id].source_key,
            "points": item.points,
        }
        for item in linked
        if item.problem_id in problems_map
    ]

    students = list(
        db.scalars(
            select(Student)
            .where(Student.role == "student")
            .order_by(Student.class_name.asc(), Student.login_name.asc())
        )
    )
    student_ids = [s.id for s in students]
    student_dicts = [
        {
            "id": s.id,
            "login_name": s.login_name,
            "full_name": s.full_name,
            "class_name": s.class_name,
        }
        for s in students
    ]

    solved_pairs = (
        set(
            db.execute(
                select(Submission.student_id, GradingRun.problem_id)
                .join(GradingRun, GradingRun.submission_id == Submission.id)
                .where(
                    Submission.student_id.in_(student_ids),
                    GradingRun.problem_id.in_(p_ids),
                    GradingRun.status == "completed",
                    GradingRun.all_passed.is_(True),
                )
                .distinct()
            ).all()
        )
        if student_ids and p_ids
        else set()
    )
    attempts_rows = (
        db.execute(
            select(Submission.student_id, Submission.problem_id, func.count(Submission.id))
            .where(
                Submission.student_id.in_(student_ids),
                Submission.problem_id.in_(p_ids),
            )
            .group_by(Submission.student_id, Submission.problem_id)
        ).all()
        if student_ids and p_ids
        else []
    )
    attempts_map = {(sid, pid): int(cnt) for sid, pid, cnt in attempts_rows}

    hints_rows = (
        db.execute(
            select(HelpQuota.student_id, HelpQuota.problem_id, HelpQuota.used_count).where(
                HelpQuota.student_id.in_(student_ids),
                HelpQuota.problem_id.in_(p_ids),
            )
        ).all()
        if student_ids and p_ids
        else []
    )
    hints_map = {(sid, pid): int(used) for sid, pid, used in hints_rows}

    csv_content = build_grade_csv_rows(
        students=student_dicts,
        assignment_items=assignment_items,
        solved_pairs=solved_pairs,
        attempts_map=attempts_map,
        hints_map=hints_map,
    )
    filename = f"bang-diem-{assignment.slug}.csv"
    return filename, csv_content

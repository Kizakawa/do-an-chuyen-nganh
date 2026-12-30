"""Kiểm thử hệ thống học tập: khảo sát chẩn đoán, theo dõi tiến độ, chẩn đoán lỗi và giao diện."""

from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace

from fastapi.testclient import TestClient
import pytest

from app.api.dependencies import get_current_student, get_current_web_student
from app.api.learning import sanitize_concept_modules, sanitize_placement_questions
from app.api.problems import sanitize_exercise_config
from app.database import get_db
from app.hints.diagnostics import check_minimum_effort, translate_python_error_vi
from app.learning.curriculum import CONCEPT_MODULES, LEVEL_ORDER, PLACEMENT_QUESTIONS
from app.learning.engine import (
    ConceptModuleStatusRecord,
    PlacementSummaryRecord,
    ProblemActivityRecord,
    ProblemMetaRecord,
    compute_student_learning_profile,
    evaluate_concept_module,
    evaluate_placement_answers,
)
from app.main import create_app
from app.problems.catalog import ALL_PROBLEMS


def _catalog_as_records() -> list[ProblemMetaRecord]:
    return [
        ProblemMetaRecord(
            id=idx,
            slug=item["slug"],
            source_key=item["source_key"],
            title=item["title"],
            function_signature=item["function_signature"],
            difficulty_level=item["difficulty_level"],
            exercise_type=item["exercise_type"],
            topic_slug=item["topic_slug"],
            bloom_level=item["bloom_level"],
            xp_reward=item["xp_reward"],
            estimated_minutes=item["estimated_minutes"],
            curriculum_order=item["curriculum_order"],
        )
        for idx, item in enumerate(ALL_PROBLEMS, start=1)
    ]


def test_placement_diagnostic_places_learners_accurately_across_l1_to_l4() -> None:
    all_correct = {q["id"]: q["correct_option"] for q in PLACEMENT_QUESTIONS}
    res_l4 = evaluate_placement_answers(all_correct)
    assert res_l4["total_score"] == 8
    assert res_l4["assessed_level"] == "L4"
    assert all(item["is_correct"] for item in res_l4["review"])

    # Đúng L1 + L2 + 1 câu L3 (5/8) -> L3
    l3_answers = {
        q["id"]: (
            q["correct_option"]
            if q["difficulty_level"] in {"L1", "L2"} or q["id"] == "PL05"
            else "A"
        )
        for q in PLACEMENT_QUESTIONS
    }
    res_l3 = evaluate_placement_answers(l3_answers)
    assert res_l3["assessed_level"] == "L3"

    # Đúng L1 + 1 câu L2 (3/8) -> L2
    l2_answers = {
        q["id"]: (
            q["correct_option"]
            if q["difficulty_level"] == "L1" or q["id"] == "PL03"
            else "D"
        )
        for q in PLACEMENT_QUESTIONS
    }
    res_l2 = evaluate_placement_answers(l2_answers)
    assert res_l2["assessed_level"] == "L2"

    # Sai toàn bộ -> L1 kèm giải thích distractor cho từng câu
    res_l1 = evaluate_placement_answers({q["id"]: "D" for q in PLACEMENT_QUESTIONS})
    assert res_l1["assessed_level"] == "L1"
    assert all(item["explanation"] for item in res_l1["review"])


def test_concept_module_grading_and_threshold() -> None:
    mod = CONCEPT_MODULES[0]
    all_right = {q["id"]: q["correct_option"] for q in mod["questions"]}
    passed_res = evaluate_concept_module(mod["module_key"], all_right)
    assert passed_res["passed"] is True
    assert passed_res["xp_earned"] == mod["xp_reward"]

    one_right = {
        mod["questions"][0]["id"]: mod["questions"][0]["correct_option"],
        mod["questions"][1]["id"]: "D",
        mod["questions"][2]["id"]: "D",
    }
    failed_res = evaluate_concept_module(mod["module_key"], one_right)
    assert failed_res["passed"] is False
    assert failed_res["xp_earned"] == 0

    with pytest.raises(ValueError, match="concept_module_not_found"):
        evaluate_concept_module("non-existent", {})


def test_mastery_engine_tracks_independence_promotion_and_recommendations() -> None:
    problems = _catalog_as_records()

    # 1. Người mới bắt đầu: mặc định L1, đề xuất khởi động Parsons / L1
    fresh = compute_student_learning_profile(
        problems=problems,
        activities={},
        latest_placement=None,
        concept_statuses={},
    )
    assert fresh["current_level"] == "L1"
    assert fresh["xp_total"] == 0
    assert fresh["solved_count"] == 0
    assert len(fresh["recommended_next"]) == 3
    assert all(rec["difficulty_level"] == "L1" for rec in fresh["recommended_next"])

    # 2. Hoàn thành tất cả bài L1 (nửa tự lực, nửa dùng 1 hint) + Concept L1 -> tự động thăng lên L2
    l1_problems = [p for p in problems if p.difficulty_level == "L1"]
    activities: dict[int, ProblemActivityRecord] = {}
    for idx, p in enumerate(l1_problems):
        activities[p.id] = ProblemActivityRecord(
            problem_id=p.id,
            submission_count=2,
            completed_run_count=2,
            solved=True,
            best_passed_count=8,
            expected_test_count=8,
            hints_used=0 if idx % 2 == 0 else 1,
        )
    # Thêm 1 bài L2 bị bế tắc (3/3 hint chưa pass) -> phải ưu tiên đẩy lên đầu recommended_next
    l2_first = next(p for p in problems if p.difficulty_level == "L2")
    activities[l2_first.id] = ProblemActivityRecord(
        problem_id=l2_first.id,
        submission_count=5,
        completed_run_count=5,
        solved=False,
        best_passed_count=4,
        expected_test_count=8,
        hints_used=3,
    )

    progressed = compute_student_learning_profile(
        problems=problems,
        activities=activities,
        latest_placement=None,
        concept_statuses={
            "concept-l1": ConceptModuleStatusRecord(
                module_key="concept-l1",
                difficulty_level="L1",
                topic_slug="loops-conditions",
                best_score=3,
                max_score=3,
                passed=True,
                attempts=1,
            )
        },
    )
    assert progressed["current_level"] == "L2"
    assert progressed["needs_attention_count"] == 1
    assert progressed["independence_rate"] == 50
    # Không phạt XP khi dùng gợi ý AI: tổng XP bằng đúng 100% tổng xp_reward các bài L1 + Concept L1
    expected_xp = sum(p.xp_reward for p in l1_problems) + CONCEPT_MODULES[0]["xp_reward"]
    assert progressed["xp_total"] == expected_xp
    assert progressed["recommended_next"][0]["slug"] == l2_first.slug
    assert progressed["recommended_next"][0]["tag"] == "Cần gỡ nút"

    # 3. Khảo sát đầu kỳ đạt L3 KHÔNG tự động nhảy cấp current_level (L1-L4 chỉ là nhãn độ khó bài tập)
    placed_l3 = compute_student_learning_profile(
        problems=problems,
        activities={},
        latest_placement=PlacementSummaryRecord(
            id=1,
            total_score=6,
            max_score=8,
            assessed_level="L3",
            topic_scores={"loops-conditions": 100, "ds-patterns": 50},
            created_at=datetime.now(UTC),
        ),
        concept_statuses={},
    )
    assert placed_l3["current_level"] == "L1"
    assert placed_l3["latest_placement"]["assessed_level"] == "L3"
    assert placed_l3["has_completed_placement"] is True
    assert [lvl["code"] for lvl in placed_l3["levels"]] == list(LEVEL_ORDER)


def test_minimum_effort_gate_and_vietnamese_error_diagnostics() -> None:
    stub = check_minimum_effort("def sum_numbers(numbers):\n    pass\n", "sum_numbers")
    assert stub.sufficient is False
    assert stub.reason_code == "insufficient_attempt"

    attempt = check_minimum_effort("def sum_numbers(numbers):\n    return 0\n", "sum_numbers")
    assert attempt.sufficient is True

    buggy = "def safe_average(numbers):\n    return sum(numbers) / len(numbers)\n"
    unchanged_debug = check_minimum_effort(
        buggy, "safe_average", exercise_type="debugging", starter_code=buggy
    )
    assert unchanged_debug.sufficient is False

    edited_debug = check_minimum_effort(
        "def safe_average(numbers):\n    if not numbers:\n        return 0\n    return sum(numbers) / len(numbers)\n",
        "safe_average",
        exercise_type="debugging",
        starter_code=buggy,
    )
    assert edited_debug.sufficient is True

    assert "ZeroDivisionError" in (
        translate_python_error_vi("runtime_error", "ZeroDivisionError: division by zero") or ""
    )
    assert "IndentationError" in (
        translate_python_error_vi("syntax_error", "IndentationError: expected an indented block") or ""
    )
    assert "NameError" in (
        translate_python_error_vi("runtime_error", "NameError: name 'totl' is not defined") or ""
    )
    assert "TLE" in (translate_python_error_vi("time_limit_exceeded", None) or "")
    assert translate_python_error_vi("passed", None) is None


def test_sanitization_never_leaks_quiz_answers_or_parsons_indentation() -> None:
    placement_qs = sanitize_placement_questions()
    assert len(placement_qs) == 8
    for q in placement_qs:
        assert "correct_option" not in q
        assert "explanations" not in q

    concept_mods = sanitize_concept_modules()
    assert len(concept_mods) == 4
    for mod in concept_mods:
        for q in mod["questions"]:
            assert "correct_option" not in q
            assert "explanations" not in q

    ps01 = next(item for item in ALL_PROBLEMS if item["source_key"] == "PS01")
    safe_cfg = sanitize_exercise_config("parsons", ps01["exercise_config"])
    assert len(safe_cfg["blocks"]) == len(ps01["exercise_config"]["blocks"])
    for block in safe_cfg["blocks"]:
        assert set(block.keys()) == {"id", "code"}


def test_learning_ui_and_api_render_cleanly_under_strict_csp(monkeypatch) -> None:
    """Kiểm tra render thật của các trang mới & API mà không cần PostgreSQL đang chạy."""
    import app.web.routes as web_routes

    fake_student = SimpleNamespace(id=1, login_name="sv01")
    fake_problems = [
        SimpleNamespace(
            id=idx,
            slug=item["slug"],
            source_key=item["source_key"],
            version=1,
            test_version=1,
            title=item["title"],
            statement=item["statement"],
            function_name=item["function_name"],
            function_signature=item["function_signature"],
            constraints_text=item["constraints_text"],
            difficulty_level=item["difficulty_level"],
            exercise_type=item["exercise_type"],
            topic_slug=item["topic_slug"],
            bloom_level=item["bloom_level"],
            xp_reward=item["xp_reward"],
            estimated_minutes=item["estimated_minutes"],
            curriculum_order=item["curriculum_order"],
            lesson_summary=item["lesson_summary"],
            starter_code=item.get("starter_code"),
            exercise_config=item.get("exercise_config", {}),
            is_published=True,
        )
        for idx, item in enumerate(ALL_PROBLEMS, start=1)
    ]
    fake_profile = compute_student_learning_profile(
        problems=_catalog_as_records(),
        activities={},
        latest_placement=None,
        concept_statuses={},
    )

    class _FakeDB:
        def scalars(self, query):
            text_q = str(query)
            if "FROM concept_attempt" in text_q:
                return []
            if "FROM test_case" in text_q:
                ps = ALL_PROBLEMS[0]["tests"][:3]
                return [
                    SimpleNamespace(
                        test_index=t["test_index"],
                        arguments_json=t["args"],
                        expected_json=t["expected"],
                        purpose=t["purpose"],
                    )
                    for t in ps
                ]
            return fake_problems

        def scalar(self, query):
            return next(p for p in fake_problems if p.source_key == "PS01")

    monkeypatch.setattr(
        web_routes, "build_student_learning_profile", lambda db, student_id: fake_profile
    )
    monkeypatch.setattr(
        web_routes, "list_student_assignments", lambda db, student_id: []
    )

    app = create_app()
    app.dependency_overrides[get_current_student] = lambda: fake_student
    app.dependency_overrides[get_current_web_student] = lambda: fake_student
    app.dependency_overrides[get_db] = lambda: _FakeDB()

    client = TestClient(app)

    # 1. Dashboard Bài tập Tuần & Tiến độ
    dash = client.get("/ui/dashboard")
    assert dash.status_code == 200
    assert "Tiến độ luyện tập theo Độ khó (L1 → L4)" in dash.text
    assert 'style="' not in dash.text

    # 2. Trang Khảo sát & Khái niệm
    place = client.get("/ui/placement")
    assert place.status_code == 200
    assert "Khảo sát Kiến thức Nền" in place.text
    assert "correct_option" not in place.text
    assert 'style="' not in place.text

    # 3. Kho bài tập đa dạng (36 bài gồm cả stdin/stdout)
    probs = client.get("/ui/problems")
    assert probs.status_code == 200
    assert probs.text.count('class="problem-card"') == 36
    assert "stdin/stdout" in probs.text
    assert 'style="' not in probs.text

    # 4. Trang làm bài Parsons (có workspace sắp xếp khối & không lộ distractor_hint)
    parsons_page = client.get("/ui/problems/ps01-parsons-double-positives")
    assert parsons_page.status_code == 200
    assert 'id="parsons-workspace"' in parsons_page.text
    assert 'id="custom-args-input"' in parsons_page.text
    assert "distractor_hint" not in parsons_page.text
    assert 'style="' not in parsons_page.text

    # 5. API Curriculum & Placement questions
    curr = client.get("/api/learning/curriculum")
    assert curr.status_code == 200
    assert len(curr.json()["levels"]) == 4
    assert len(curr.json()["topics"]) == 6

    pqs = client.get("/api/learning/placement/questions")
    assert pqs.status_code == 200
    assert pqs.json()["total_questions"] == 8
    assert "correct_option" not in pqs.text

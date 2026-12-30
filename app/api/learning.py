"""REST API cho hệ thống học tập: Hồ sơ trình độ, Đánh giá đầu vào (Placement) & Kiểm tra Khái niệm."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_student, require_csrf
from app.api.schemas import QuizSubmitRequest
from app.database import get_db
from app.learning.assignments import list_student_assignments
from app.learning.curriculum import (
    CONCEPT_MODULES,
    EXERCISE_TYPE_DEFINITIONS,
    LEVEL_DEFINITIONS,
    LEVEL_ORDER,
    PLACEMENT_QUESTIONS,
    TOPIC_DEFINITIONS,
)
from app.learning.engine import (
    build_student_learning_profile,
    evaluate_concept_module,
    evaluate_placement_answers,
    get_concept_module,
)
from app.models import ConceptAttempt, PlacementAttempt, Student


router = APIRouter(prefix="/api/learning", tags=["learning"])


def sanitize_placement_questions() -> list[dict[str, Any]]:
    """Chỉ trả đề bài và phương án chọn; tuyệt đối không lộ đáp án đúng trước khi nộp."""
    return [
        {
            "id": q["id"],
            "difficulty_level": q["difficulty_level"],
            "topic_slug": q["topic_slug"],
            "topic_name": TOPIC_DEFINITIONS[q["topic_slug"]]["short_name"],
            "prompt": q["prompt"],
            "code": q.get("code", ""),
            "options": q["options"],
        }
        for q in PLACEMENT_QUESTIONS
    ]


def sanitize_concept_modules(
    concept_attempts: list[ConceptAttempt] | None = None,
) -> list[dict[str, Any]]:
    by_key: dict[str, list[ConceptAttempt]] = {}
    for attempt in concept_attempts or []:
        by_key.setdefault(attempt.module_key, []).append(attempt)

    modules: list[dict[str, Any]] = []
    for mod in CONCEPT_MODULES:
        attempts = by_key.get(mod["module_key"], [])
        best_score = max((a.score for a in attempts), default=0)
        passed = any(a.passed for a in attempts)
        modules.append(
            {
                "module_key": mod["module_key"],
                "difficulty_level": mod["difficulty_level"],
                "topic_slug": mod["topic_slug"],
                "topic_name": TOPIC_DEFINITIONS[mod["topic_slug"]]["name"],
                "title": mod["title"],
                "description": mod["description"],
                "xp_reward": mod["xp_reward"],
                "question_count": len(mod["questions"]),
                "best_score": best_score,
                "passed": passed,
                "attempts": len(attempts),
                "questions": [
                    {
                        "id": q["id"],
                        "prompt": q["prompt"],
                        "code": q.get("code", ""),
                        "options": q["options"],
                    }
                    for q in mod["questions"]
                ],
            }
        )
    return modules


@router.get("/curriculum")
def get_curriculum_metadata(
    _: Student = Depends(get_current_student),
) -> dict[str, Any]:
    return {
        "levels": [LEVEL_DEFINITIONS[code] for code in LEVEL_ORDER],
        "topics": list(TOPIC_DEFINITIONS.values()),
        "exercise_types": list(EXERCISE_TYPE_DEFINITIONS.values()),
    }


@router.get("/assignments")
def get_my_assignments(
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_student),
) -> dict[str, Any]:
    return {"assignments": list_student_assignments(db, student.id)}


@router.get("/profile")
def get_learning_profile(
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_student),
) -> dict[str, Any]:
    profile = build_student_learning_profile(db, student.id)
    # Ẩn map nội bộ problem_progress bằng dạng key string cho JSON rõ ràng
    return {
        **{k: v for k, v in profile.items() if k != "problem_progress"},
        "problem_progress": {str(pid): info for pid, info in profile["problem_progress"].items()},
    }


@router.get("/placement/questions")
def get_placement_questions(
    _: Student = Depends(get_current_student),
) -> dict[str, Any]:
    return {
        "total_questions": len(PLACEMENT_QUESTIONS),
        "questions": sanitize_placement_questions(),
    }


@router.post("/placement/submit", status_code=status.HTTP_200_OK)
def submit_placement_diagnostic(
    payload: QuizSubmitRequest,
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_student),
    _: None = Depends(require_csrf),
) -> dict[str, Any]:
    result = evaluate_placement_answers(payload.answers)
    attempt = PlacementAttempt(
        student_id=student.id,
        total_score=result["total_score"],
        max_score=result["max_score"],
        assessed_level=result["assessed_level"],
        topic_scores_json=result["topic_scores"],
        answers_json=payload.answers,
    )
    db.add(attempt)
    db.commit()
    db.refresh(attempt)
    profile = build_student_learning_profile(db, student.id)
    return {
        "attempt_id": attempt.id,
        **result,
        "updated_current_level": profile["current_level"],
        "recommended_next": profile["recommended_next"],
    }


@router.get("/concepts")
def list_concept_modules(
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_student),
) -> dict[str, Any]:
    attempts = list(
        db.scalars(select(ConceptAttempt).where(ConceptAttempt.student_id == student.id))
    )
    return {"modules": sanitize_concept_modules(attempts)}


@router.post("/concepts/{module_key}/submit", status_code=status.HTTP_200_OK)
def submit_concept_module(
    module_key: str,
    payload: QuizSubmitRequest,
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_student),
    _: None = Depends(require_csrf),
) -> dict[str, Any]:
    if get_concept_module(module_key) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="concept_module_not_found",
        )
    result = evaluate_concept_module(module_key, payload.answers)
    attempt = ConceptAttempt(
        student_id=student.id,
        module_key=result["module_key"],
        difficulty_level=result["difficulty_level"],
        topic_slug=result["topic_slug"],
        score=result["score"],
        max_score=result["max_score"],
        passed=result["passed"],
        answers_json=payload.answers,
    )
    db.add(attempt)
    db.commit()
    db.refresh(attempt)
    profile = build_student_learning_profile(db, student.id)
    return {
        "attempt_id": attempt.id,
        **result,
        "updated_current_level": profile["current_level"],
        "updated_xp_total": profile["xp_total"],
    }

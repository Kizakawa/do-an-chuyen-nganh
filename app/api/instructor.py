"""REST API dành riêng cho Giảng viên (RBAC role='instructor')."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.dependencies import require_csrf, require_instructor
from app.api.schemas import (
    AssignmentCreateRequest,
    AssignmentPolicyUpdateRequest,
    EscalationResolveRequest,
    InstructorProblemCreateRequest,
    StudentCsvImportRequest,
)
from app.database import get_db
from app.instructor.service import (
    build_instructor_dashboard,
    create_assignment,
    export_assignment_grades_csv,
    import_students_csv,
    resolve_escalation,
    update_assignment_policy,
    validate_and_create_problem,
)
from app.models import Student


router = APIRouter(prefix="/api/instructor", tags=["instructor"])


@router.get("/dashboard")
def get_instructor_dashboard(
    db: Session = Depends(get_db),
    _: Student = Depends(require_instructor),
) -> dict[str, Any]:
    return build_instructor_dashboard(db)


@router.post("/assignments", status_code=status.HTTP_201_CREATED)
def create_weekly_assignment(
    payload: AssignmentCreateRequest,
    db: Session = Depends(get_db),
    instructor: Student = Depends(require_instructor),
    _: None = Depends(require_csrf),
) -> dict[str, Any]:
    try:
        assignment = create_assignment(db, payload, created_by_id=instructor.id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc
    return {
        "id": assignment.id,
        "slug": assignment.slug,
        "title": assignment.title,
        "week_number": assignment.week_number,
        "mode": assignment.mode,
        "max_hint_quota_override": assignment.max_hint_quota_override,
        "is_published": assignment.is_published,
    }


@router.patch("/assignments/{assignment_id}")
def patch_weekly_assignment(
    assignment_id: int,
    payload: AssignmentPolicyUpdateRequest,
    db: Session = Depends(get_db),
    _: Student = Depends(require_instructor),
    _csrf: None = Depends(require_csrf),
) -> dict[str, Any]:
    assignment = update_assignment_policy(db, assignment_id, payload)
    if assignment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="assignment_not_found"
        )
    return {
        "id": assignment.id,
        "slug": assignment.slug,
        "mode": assignment.mode,
        "max_hint_quota_override": assignment.max_hint_quota_override,
        "cooldown_seconds_override": assignment.cooldown_seconds_override,
        "is_published": assignment.is_published,
    }


@router.get("/assignments/{assignment_id}/export-grades.csv")
def export_grades_csv(
    assignment_id: int,
    db: Session = Depends(get_db),
    _: Student = Depends(require_instructor),
) -> Response:
    exported = export_assignment_grades_csv(db, assignment_id)
    if exported is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="assignment_not_found"
        )
    filename, csv_content = exported
    return Response(
        content=csv_content.encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/students/import-csv")
def import_students_from_csv(
    payload: StudentCsvImportRequest,
    db: Session = Depends(get_db),
    _: Student = Depends(require_instructor),
    _csrf: None = Depends(require_csrf),
) -> dict[str, Any]:
    return import_students_csv(db, payload.csv_text)


@router.post("/problems", status_code=status.HTTP_201_CREATED)
def author_new_problem(
    payload: InstructorProblemCreateRequest,
    db: Session = Depends(get_db),
    _: Student = Depends(require_instructor),
    _csrf: None = Depends(require_csrf),
) -> dict[str, Any]:
    try:
        problem = validate_and_create_problem(db, payload)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc
    return {
        "id": problem.id,
        "source_key": problem.source_key,
        "slug": problem.slug,
        "title": problem.title,
        "io_mode": problem.io_mode,
        "difficulty_level": problem.difficulty_level,
    }


@router.post("/escalations/{escalation_id}/resolve")
def resolve_student_escalation(
    escalation_id: int,
    payload: EscalationResolveRequest,
    db: Session = Depends(get_db),
    instructor: Student = Depends(require_instructor),
    _: None = Depends(require_csrf),
) -> dict[str, Any]:
    record = resolve_escalation(
        db,
        escalation_id,
        instructor_id=instructor.id,
        reply_text=payload.instructor_reply,
    )
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="escalation_not_found"
        )
    return {
        "id": record.id,
        "status": record.status,
        "instructor_reply": record.instructor_reply,
        "resolved_at": record.resolved_at.isoformat() if record.resolved_at else None,
    }

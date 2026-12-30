import threading

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_student, require_csrf
from app.api.schemas import (
    DirectHintRequestCreate,
    EscalationCreate,
    EscalationItemResponse,
    HintFeedbackCreate,
    HintRequestResponse,
    HistoryHintItem,
    ProblemHintsResponse,
    SubmissionHintCreate,
    WorkedExampleSchema,
)
from app.api.serializers import serialize_hint_request, serialize_quota_status
from app.config import Settings, get_settings
from app.database import SessionLocal, get_db
from app.hints.service import HintOrchestrationService, HintRequestRejectedError
from app.learning.curriculum import TOPIC_WORKED_EXAMPLES
from app.models import HelpEscalation, Problem, Student, Submission


router = APIRouter(prefix="/api", tags=["hints"])

# Vách ngăn cô lập tài nguyên (Non-blocking Bulkhead Semaphore):
# Giới hạn cứng tối đa 15 luồng đồng thời được phép đi vào vùng gọi LLM bên trong Default AnyIO Threadpool (40 tokens).
# Request thứ 16 sẽ fail-fast (429 llm_busy) trong < 0.1ms và trả lại luồng ngay lập tức,
# đảm bảo luôn có tối thiểu 25/40 token rảnh rỗi cho get_current_student, xem đề bài và nộp bài.
MAX_CONCURRENT_LLM_REQUESTS = 15
LLM_BULKHEAD_SEMAPHORE = threading.BoundedSemaphore(MAX_CONCURRENT_LLM_REQUESTS)

_hint_service_lock = threading.Lock()
_cached_hint_settings: Settings | None = None
_cached_hint_service: HintOrchestrationService | None = None


def get_hint_service() -> HintOrchestrationService:
    global _cached_hint_settings, _cached_hint_service
    current_settings = get_settings()
    with _hint_service_lock:
        if (
            _cached_hint_service is None
            or _cached_hint_settings is not current_settings
        ):
            if _cached_hint_service is not None:
                close_fn = getattr(_cached_hint_service.adapter, "close", None)
                if callable(close_fn):
                    close_fn()
            _cached_hint_service = HintOrchestrationService(
                SessionLocal, settings=current_settings
            )
            _cached_hint_settings = current_settings
        return _cached_hint_service


def _rejection_response(exc: HintRequestRejectedError) -> JSONResponse:
    content: dict[str, object] = {
        "detail": exc.code,
        "error_code": exc.code,
    }
    if exc.retry_after_seconds is not None:
        content["retry_after_seconds"] = exc.retry_after_seconds
    if exc.remaining_count is not None:
        content["remaining_count"] = exc.remaining_count
    headers = (
        {"Retry-After": str(exc.retry_after_seconds)}
        if exc.retry_after_seconds is not None
        else None
    )
    return JSONResponse(
        status_code=exc.status_code,
        content=content,
        headers=headers,
    )


def _busy_response() -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        content={
            "detail": "llm_busy",
            "error_code": "llm_busy",
            "retry_after_seconds": 5,
        },
        headers={"Retry-After": "5"},
    )


def _execute_hint_request_with_bulkhead(
    service: HintOrchestrationService,
    *,
    student_id: int,
    submission_id: int,
    grading_run_id: int,
    request_key: str,
) -> HintRequestResponse | JSONResponse:
    if get_settings().hint_execution_mode == "worker":
        try:
            req, quota_view = service.enqueue_hint(
                student_id=student_id,
                submission_id=submission_id,
                grading_run_id=grading_run_id,
                request_key=request_key,
            )
        except HintRequestRejectedError as exc:
            return _rejection_response(exc)
        payload = serialize_hint_request(req, quota_view)
        return JSONResponse(
            status_code=(
                status.HTTP_202_ACCEPTED
                if req.status == "processing"
                else status.HTTP_200_OK
            ),
            content=jsonable_encoder(payload),
        )
    if not LLM_BULKHEAD_SEMAPHORE.acquire(blocking=False):
        return _busy_response()
    try:
        req, quota_view = service.request_hint(
            student_id=student_id,
            submission_id=submission_id,
            grading_run_id=grading_run_id,
            request_key=request_key,
        )
    except HintRequestRejectedError as exc:
        return _rejection_response(exc)
    finally:
        LLM_BULKHEAD_SEMAPHORE.release()
    return serialize_hint_request(req, quota_view)


@router.post(
    "/submissions/{submission_id}/hints",
    response_model=HintRequestResponse,
    status_code=status.HTTP_200_OK,
)
def request_submission_hint(
    submission_id: int,
    payload: SubmissionHintCreate,
    student: Student = Depends(get_current_student),
    service: HintOrchestrationService = Depends(get_hint_service),
    _: None = Depends(require_csrf),
) -> HintRequestResponse | JSONResponse:
    return _execute_hint_request_with_bulkhead(
        service,
        student_id=student.id,
        submission_id=submission_id,
        grading_run_id=payload.grading_run_id,
        request_key=payload.request_key,
    )


@router.post(
    "/hint-requests",
    response_model=HintRequestResponse,
    status_code=status.HTTP_200_OK,
)
def create_hint_request(
    payload: DirectHintRequestCreate,
    student: Student = Depends(get_current_student),
    service: HintOrchestrationService = Depends(get_hint_service),
    _: None = Depends(require_csrf),
) -> HintRequestResponse | JSONResponse:
    return _execute_hint_request_with_bulkhead(
        service,
        student_id=student.id,
        submission_id=payload.submission_id,
        grading_run_id=payload.grading_run_id,
        request_key=payload.request_key,
    )


@router.get("/hint-requests/{request_id}", response_model=HintRequestResponse)
def get_hint_request(
    request_id: int,
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_student),
    service: HintOrchestrationService = Depends(get_hint_service),
) -> HintRequestResponse:
    found = service.get_hint_request(
        db,
        student_id=student.id,
        request_id=request_id,
    )
    if found is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="hint_request_not_found",
        )
    req, quota_view = found
    return serialize_hint_request(req, quota_view)


@router.get("/problems/{slug}/hints", response_model=ProblemHintsResponse)
def get_problem_hints_and_quota(
    slug: str,
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_student),
    service: HintOrchestrationService = Depends(get_hint_service),
) -> ProblemHintsResponse:
    result = service.list_problem_hints(
        db,
        student_id=student.id,
        problem_slug=slug,
    )
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="problem_not_found",
        )
    quota_view, hints = result
    problem = db.scalar(
        select(Problem).where(Problem.slug == slug, Problem.is_published.is_(True))
    )
    worked_example = None
    escalations: list[EscalationItemResponse] = []
    if problem is not None:
        if quota_view.max_quota > 0 and problem.topic_slug in TOPIC_WORKED_EXAMPLES:
            worked_example = WorkedExampleSchema(
                **TOPIC_WORKED_EXAMPLES[problem.topic_slug]
            )
        esc_rows = list(
            db.scalars(
                select(HelpEscalation)
                .where(
                    HelpEscalation.student_id == student.id,
                    HelpEscalation.problem_id == problem.id,
                )
                .order_by(HelpEscalation.created_at.desc(), HelpEscalation.id.desc())
                .limit(10)
            )
        )
        escalations = [
            EscalationItemResponse(
                id=row.id,
                problem_id=row.problem_id,
                submission_id=row.submission_id,
                student_note=row.student_note,
                status=row.status,
                instructor_reply=row.instructor_reply,
                created_at=row.created_at,
                resolved_at=row.resolved_at,
            )
            for row in esc_rows
        ]
    return ProblemHintsResponse(
        quota=serialize_quota_status(quota_view),
        hints=[
            HistoryHintItem(
                request_id=hint.id,
                grading_run_id=hint.grading_run_id,
                level=hint.level,  # type: ignore[arg-type]
                hint_text=hint.hint_text or "",
                prompt_version=hint.prompt_version,
                model_id=hint.model_id,
                created_at=hint.created_at,
                completed_at=hint.completed_at,
                student_rating=getattr(hint, "student_rating", None),
                student_feedback=getattr(hint, "student_feedback", None),
            )
            for hint in hints
            if hint.hint_text
        ],
        worked_example=worked_example,
        escalations=escalations,
    )


@router.post("/hint-requests/{request_id}/feedback", status_code=status.HTTP_200_OK)
def submit_hint_feedback(
    request_id: int,
    payload: HintFeedbackCreate,
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_student),
    service: HintOrchestrationService = Depends(get_hint_service),
    _: None = Depends(require_csrf),
) -> dict[str, object]:
    updated = service.rate_hint_request(
        db,
        student_id=student.id,
        request_id=request_id,
        rating=payload.rating,
        feedback=payload.feedback,
    )
    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="hint_request_not_found",
        )
    return {
        "request_id": updated.id,
        "student_rating": updated.student_rating,
        "student_feedback": updated.student_feedback,
    }


@router.post(
    "/problems/{slug}/escalate",
    response_model=EscalationItemResponse,
    status_code=status.HTTP_201_CREATED,
)
def escalate_problem_to_instructor(
    slug: str,
    payload: EscalationCreate,
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_student),
    _: None = Depends(require_csrf),
) -> EscalationItemResponse:
    problem = db.scalar(
        select(Problem).where(Problem.slug == slug, Problem.is_published.is_(True))
    )
    if problem is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="problem_not_found"
        )
    submission_id = payload.submission_id
    if submission_id is not None:
        owned_sub = db.scalar(
            select(Submission.id).where(
                Submission.id == submission_id,
                Submission.student_id == student.id,
                Submission.problem_id == problem.id,
            )
        )
        if owned_sub is None:
            submission_id = None

    note = payload.student_note.strip()
    if len(note) < 5:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="student_note_too_short",
        )
    existing_open = db.scalar(
        select(HelpEscalation)
        .where(
            HelpEscalation.student_id == student.id,
            HelpEscalation.problem_id == problem.id,
            HelpEscalation.status == "open",
        )
        .with_for_update()
    )
    if existing_open is not None:
        existing_open.student_note = note
        if submission_id is not None:
            existing_open.submission_id = submission_id
        record = existing_open
    else:
        record = HelpEscalation(
            student_id=student.id,
            problem_id=problem.id,
            submission_id=submission_id,
            student_note=note,
            status="open",
        )
        db.add(record)
    db.commit()
    db.refresh(record)
    return EscalationItemResponse(
        id=record.id,
        problem_id=record.problem_id,
        submission_id=record.submission_id,
        student_note=record.student_note,
        status=record.status,
        instructor_reply=record.instructor_reply,
        created_at=record.created_at,
        resolved_at=record.resolved_at,
    )

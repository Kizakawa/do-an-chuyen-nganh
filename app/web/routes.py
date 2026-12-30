from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_web_student, require_web_instructor
from app.api.learning import sanitize_concept_modules, sanitize_placement_questions
from app.api.problems import sanitize_exercise_config
from app.api.serializers import serialize_history
from app.config import get_settings
from app.database import get_db
from app.instructor.service import build_instructor_dashboard
from app.learning.assignments import list_student_assignments
from app.learning.curriculum import (
    EXERCISE_TYPE_DEFINITIONS,
    IO_MODE_DEFINITIONS,
    LEVEL_DEFINITIONS,
    LEVEL_ORDER,
    TOPIC_DEFINITIONS,
    TOPIC_WORKED_EXAMPLES,
)
from app.learning.engine import build_student_learning_profile
from app.models import ConceptAttempt, Problem, Student, TestCase


BASE_DIR = Path(__file__).resolve().parent.parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
router = APIRouter(tags=["web"], include_in_schema=False)


def _page_context(
    student: Student,
    *,
    active_nav: str = "problems",
    **extra: object,
) -> dict[str, object]:
    settings = get_settings()
    return {
        "student": student,
        "student_role": getattr(student, "role", "student"),
        "auth_mode": settings.auth_mode,
        "csrf_cookie_name": settings.auth_csrf_cookie_name,
        "pyodide_index_url": settings.pyodide_index_url.rstrip("/") + "/",
        "active_nav": active_nav,
        **extra,
    }


@router.get("/", response_class=RedirectResponse)
def index() -> RedirectResponse:
    return RedirectResponse(url="/ui/dashboard", status_code=302)


@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request) -> HTMLResponse:
    if get_settings().auth_mode == "demo":
        return RedirectResponse(url="/ui/dashboard", status_code=302)
    return templates.TemplateResponse(request=request, name="login.html", context={})


@router.get("/ui/dashboard", response_class=HTMLResponse)
def learning_dashboard_page(
    request: Request,
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_web_student),
) -> HTMLResponse:
    profile = build_student_learning_profile(db, student.id)
    assignments = list_student_assignments(db, student.id)
    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context=_page_context(
            student,
            active_nav="dashboard",
            profile=profile,
            assignments=assignments,
        ),
    )


@router.get("/ui/placement", response_class=HTMLResponse)
def placement_page(
    request: Request,
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_web_student),
) -> HTMLResponse:
    profile = build_student_learning_profile(db, student.id)
    concept_attempts = list(
        db.scalars(select(ConceptAttempt).where(ConceptAttempt.student_id == student.id))
    )
    return templates.TemplateResponse(
        request=request,
        name="placement.html",
        context=_page_context(
            student,
            active_nav="placement",
            profile=profile,
            placement_questions=sanitize_placement_questions(),
            concept_modules=sanitize_concept_modules(concept_attempts),
            level_definitions=LEVEL_DEFINITIONS,
        ),
    )


@router.get("/ui/problems", response_class=HTMLResponse)
def problem_list_page(
    request: Request,
    level: str | None = Query(default=None),
    exercise_type: str | None = Query(default=None),
    io_mode: str | None = Query(default=None),
    topic: str | None = Query(default=None),
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_web_student),
) -> HTMLResponse:
    valid_level = level if level in LEVEL_DEFINITIONS else None
    valid_type = exercise_type if exercise_type in {"coding", "debugging", "parsons"} else None
    valid_io_mode = io_mode if io_mode in {"function", "stdio"} else None
    valid_topic = topic if topic in TOPIC_DEFINITIONS else None

    profile = build_student_learning_profile(db, student.id)
    query = select(Problem).where(Problem.is_published.is_(True))
    if valid_level:
        query = query.where(Problem.difficulty_level == valid_level)
    if valid_type:
        query = query.where(Problem.exercise_type == valid_type)
    if valid_io_mode:
        query = query.where(Problem.io_mode == valid_io_mode)
    if valid_topic:
        query = query.where(Problem.topic_slug == valid_topic)

    problems = list(
        db.scalars(
            query.order_by(Problem.curriculum_order, Problem.source_key, Problem.version)
        )
    )
    return templates.TemplateResponse(
        request=request,
        name="problems.html",
        context=_page_context(
            student,
            active_nav="problems",
            problems=problems,
            profile=profile,
            problem_progress=profile["problem_progress"],
            level_order=LEVEL_ORDER,
            level_definitions=LEVEL_DEFINITIONS,
            topic_definitions=TOPIC_DEFINITIONS,
            exercise_type_definitions=EXERCISE_TYPE_DEFINITIONS,
            io_mode_definitions=IO_MODE_DEFINITIONS,
            active_level=valid_level,
            active_type=valid_type,
            active_io_mode=valid_io_mode,
            active_topic=valid_topic,
        ),
    )


@router.get("/ui/problems/{slug}", response_class=HTMLResponse)
def problem_detail_page(
    slug: str,
    request: Request,
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_web_student),
) -> HTMLResponse:
    problem = db.scalar(
        select(Problem).where(Problem.slug == slug, Problem.is_published.is_(True))
    )
    if problem is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="problem_not_found")
    public_tests = list(
        db.scalars(
            select(TestCase)
            .where(
                TestCase.problem_id == problem.id,
                TestCase.test_version == problem.test_version,
                TestCase.is_public.is_(True),
            )
            .order_by(TestCase.test_index)
        )
    )
    profile = build_student_learning_profile(db, student.id)
    problem_state = profile["problem_progress"].get(problem.id)
    next_recommended = next(
        (rec for rec in profile["recommended_next"] if rec["slug"] != problem.slug),
        None,
    )
    safe_config = sanitize_exercise_config(problem.exercise_type, problem.exercise_config)
    io_mode = getattr(problem, "io_mode", "function")
    if problem.starter_code:
        initial_code = problem.starter_code
    elif io_mode == "stdio":
        initial_code = "# Đọc dữ liệu từ stdin bằng input() và in kết quả bằng print()\n"
    else:
        initial_code = f"def {problem.function_signature}:\n    pass\n"

    return templates.TemplateResponse(
        request=request,
        name="problem_detail.html",
        context=_page_context(
            student,
            active_nav="problems",
            problem=problem,
            io_mode=io_mode,
            public_tests=public_tests,
            level_info=LEVEL_DEFINITIONS.get(problem.difficulty_level, LEVEL_DEFINITIONS["L1"]),
            topic_info=TOPIC_DEFINITIONS.get(problem.topic_slug, TOPIC_DEFINITIONS["loops-conditions"]),
            exercise_type_info=EXERCISE_TYPE_DEFINITIONS.get(
                problem.exercise_type, EXERCISE_TYPE_DEFINITIONS["coding"]
            ),
            worked_example=TOPIC_WORKED_EXAMPLES.get(problem.topic_slug),
            safe_exercise_config=safe_config,
            initial_code=initial_code,
            problem_state=problem_state,
            next_recommended=next_recommended,
        ),
    )


@router.get("/ui/history", response_class=HTMLResponse)
def history_page(
    request: Request,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_web_student),
) -> HTMLResponse:
    settings = get_settings()
    history = serialize_history(
        db,
        student.id,
        limit=min(limit, settings.history_max_items),
        offset=offset,
    )
    return templates.TemplateResponse(
        request=request,
        name="history.html",
        context=_page_context(student, active_nav="history", history=history),
    )


@router.get("/ui/instructor", response_class=HTMLResponse)
def instructor_dashboard_page(
    request: Request,
    db: Session = Depends(get_db),
    instructor: Student = Depends(require_web_instructor),
) -> HTMLResponse:
    dashboard = build_instructor_dashboard(db)
    return templates.TemplateResponse(
        request=request,
        name="instructor.html",
        context=_page_context(
            instructor,
            active_nav="instructor",
            dashboard=dashboard,
            level_order=LEVEL_ORDER,
            topic_definitions=TOPIC_DEFINITIONS,
        ),
    )

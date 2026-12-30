from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_student
from app.api.schemas import ProblemDetail, ProblemSummary, PublicTestExample
from app.database import get_db
from app.models import Problem, Student, TestCase


router = APIRouter(prefix="/api/problems", tags=["problems"])


def sanitize_exercise_config(exercise_type: str, config: dict[str, Any] | None) -> dict[str, Any]:
    """Lọc bỏ đáp án thụt lề/gợi ý distractor khỏi exercise_config trước khi gửi xuống trình duyệt."""
    raw = dict(config or {})
    cleaned: dict[str, Any] = {}
    if "concept_tags" in raw:
        cleaned["concept_tags"] = raw["concept_tags"]
    if "bug_category" in raw:
        cleaned["bug_category"] = raw["bug_category"]
    if exercise_type == "parsons" and isinstance(raw.get("blocks"), list):
        cleaned["blocks"] = [
            {"id": str(block["id"]), "code": str(block["code"])}
            for block in raw["blocks"]
            if isinstance(block, dict) and "id" in block and "code" in block
        ]
    return cleaned


@router.get("", response_model=list[ProblemSummary])
def list_problems(
    level: str | None = Query(default=None, pattern="^L[1-4]$"),
    exercise_type: str | None = Query(default=None, pattern="^(coding|debugging|parsons)$"),
    io_mode: str | None = Query(default=None, pattern="^(function|stdio)$"),
    topic: str | None = Query(default=None, max_length=60),
    db: Session = Depends(get_db),
    _: Student = Depends(get_current_student),
) -> list[ProblemSummary]:
    query = select(Problem).where(Problem.is_published.is_(True))
    if level is not None:
        query = query.where(Problem.difficulty_level == level)
    if exercise_type is not None:
        query = query.where(Problem.exercise_type == exercise_type)
    if io_mode is not None:
        query = query.where(Problem.io_mode == io_mode)
    if topic is not None:
        query = query.where(Problem.topic_slug == topic)
    query = query.order_by(Problem.curriculum_order, Problem.source_key, Problem.version)

    problems = db.scalars(query)
    return [
        ProblemSummary(
            id=problem.id,
            slug=problem.slug,
            source_key=problem.source_key,
            title=problem.title,
            function_signature=problem.function_signature,
            version=problem.version,
            difficulty_level=problem.difficulty_level,
            exercise_type=problem.exercise_type,
            io_mode=getattr(problem, "io_mode", "function"),
            topic_slug=problem.topic_slug,
            bloom_level=problem.bloom_level,
            xp_reward=problem.xp_reward,
            estimated_minutes=problem.estimated_minutes,
            curriculum_order=problem.curriculum_order,
            external_resource_url=getattr(problem, "external_resource_url", None),
        )
        for problem in problems
    ]


@router.get("/{slug}", response_model=ProblemDetail)
def get_problem(
    slug: str,
    db: Session = Depends(get_db),
    _: Student = Depends(get_current_student),
) -> ProblemDetail:
    problem = db.scalar(
        select(Problem).where(Problem.slug == slug, Problem.is_published.is_(True))
    )
    if problem is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="problem_not_found")
    public_tests = db.scalars(
        select(TestCase)
        .where(
            TestCase.problem_id == problem.id,
            TestCase.test_version == problem.test_version,
            TestCase.is_public.is_(True),
        )
        .order_by(TestCase.test_index)
    )
    return ProblemDetail(
        id=problem.id,
        slug=problem.slug,
        source_key=problem.source_key,
        title=problem.title,
        function_signature=problem.function_signature,
        version=problem.version,
        difficulty_level=problem.difficulty_level,
        exercise_type=problem.exercise_type,
        io_mode=getattr(problem, "io_mode", "function"),
        topic_slug=problem.topic_slug,
        bloom_level=problem.bloom_level,
        xp_reward=problem.xp_reward,
        estimated_minutes=problem.estimated_minutes,
        curriculum_order=problem.curriculum_order,
        external_resource_url=getattr(problem, "external_resource_url", None),
        statement=problem.statement,
        constraints_text=problem.constraints_text,
        lesson_summary=problem.lesson_summary,
        starter_code=problem.starter_code,
        exercise_config=sanitize_exercise_config(
            problem.exercise_type, problem.exercise_config
        ),
        public_tests=[
            PublicTestExample(
                test_index=test.test_index,
                args=test.arguments_json,
                expected=test.expected_json,
                purpose=test.purpose,
            )
            for test in public_tests
        ],
    )

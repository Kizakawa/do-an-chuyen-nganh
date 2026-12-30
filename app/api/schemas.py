from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class PublicTestExample(BaseModel):
    test_index: int
    args: list[Any] | dict[str, Any]
    expected: Any
    purpose: str


class ProblemSummary(BaseModel):
    id: int
    slug: str
    source_key: str = ""
    title: str
    function_signature: str
    version: int
    difficulty_level: str = "L1"
    exercise_type: str = "coding"
    io_mode: str = "function"
    topic_slug: str = "loops-conditions"
    bloom_level: str = "apply"
    xp_reward: int = 100
    estimated_minutes: int = 10
    curriculum_order: int = 100
    external_resource_url: str | None = None


class ProblemDetail(ProblemSummary):
    statement: str
    constraints_text: str
    lesson_summary: str = ""
    starter_code: str | None = None
    exercise_config: dict[str, Any] = Field(default_factory=dict)
    public_tests: list[PublicTestExample]


class SubmissionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    problem_id: int
    source_code: str = Field(min_length=1)


class SubmissionAccepted(BaseModel):
    submission_id: int
    grading_run_id: int
    status: Literal["queued"]


class PublicTestResult(BaseModel):
    test_index: int
    status: str
    args: list[Any] | dict[str, Any]
    expected: Any
    actual: Any | None = None
    error_summary: str | None = None
    diagnostic_vi: str | None = None


class GradingSummary(BaseModel):
    expected_test_count: int
    recorded_test_count: int
    passed_count: int
    failed_count: int


class GradingRunResponse(BaseModel):
    submission_id: int
    grading_run_id: int
    problem_id: int
    status: str
    all_passed: bool | None
    technical_error_code: str | None
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None
    summary: GradingSummary
    public_results: list[PublicTestResult]


class HistoryRun(BaseModel):
    grading_run_id: int
    status: str
    all_passed: bool | None
    expected_test_count: int
    passed_count: int
    finished_at: datetime | None


class HistoryHintItem(BaseModel):
    request_id: int
    grading_run_id: int
    level: Literal["KM", "KH"]
    hint_text: str
    prompt_version: str
    model_id: str
    created_at: datetime
    completed_at: datetime | None
    student_rating: Literal["helpful", "unhelpful"] | None = None
    student_feedback: str | None = None


class SubmissionHistoryItem(BaseModel):
    submission_id: int
    problem_id: int
    problem_slug: str
    problem_title: str
    source_code: str
    submitted_at: datetime
    runs: list[HistoryRun]
    hints: list[HistoryHintItem] = Field(default_factory=list)


class SubmissionHintCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    grading_run_id: int
    request_key: str = Field(min_length=1, max_length=120)


class DirectHintRequestCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    submission_id: int
    grading_run_id: int
    request_key: str = Field(min_length=1, max_length=120)


class QuotaStatusResponse(BaseModel):
    problem_id: int
    used_count: int
    max_quota: int
    remaining_count: int
    next_level: Literal["KM", "KH"] | None
    cooldown_remaining_seconds: int
    next_allowed_at: datetime | None
    has_processing_request: bool
    hints_enabled: bool = True


class HintRequestResponse(BaseModel):
    request_id: int
    submission_id: int
    grading_run_id: int
    problem_id: int
    request_key: str
    level: Literal["KM", "KH"]
    status: str
    hint_text: str | None
    error_code: str | None
    is_leaked: bool
    prompt_version: str
    model_id: str
    created_at: datetime
    completed_at: datetime | None
    student_rating: Literal["helpful", "unhelpful"] | None = None
    student_feedback: str | None = None
    quota: QuotaStatusResponse


class WorkedExampleSchema(BaseModel):
    title: str
    problem_prompt: str
    sample_code: str
    checklist: list[str] = Field(default_factory=list)


class EscalationItemResponse(BaseModel):
    id: int
    problem_id: int
    submission_id: int | None
    student_note: str
    status: str
    instructor_reply: str | None
    created_at: datetime
    resolved_at: datetime | None


class ProblemHintsResponse(BaseModel):
    quota: QuotaStatusResponse
    hints: list[HistoryHintItem]
    worked_example: WorkedExampleSchema | None = None
    escalations: list[EscalationItemResponse] = Field(default_factory=list)


class HintFeedbackCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rating: Literal["helpful", "unhelpful"]
    feedback: str | None = Field(default=None, max_length=500)


class EscalationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    student_note: str = Field(min_length=5, max_length=1000)
    submission_id: int | None = None


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    login_name: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=512)


class CurrentStudentResponse(BaseModel):
    id: int
    login_name: str
    role: str = "student"
    full_name: str = ""


class DemoSwitchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    login_name: str = Field(min_length=2, max_length=32)


class QuizSubmitRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    answers: dict[str, str] = Field(default_factory=dict)


class AssignmentItemInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    problem_id: int
    points: int = Field(default=10, ge=1, le=100)


class AssignmentCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    slug: str = Field(min_length=2, max_length=120, pattern=r"^[a-z0-9-]+$")
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(default="", max_length=2000)
    week_number: int = Field(default=1, ge=1, le=52)
    mode: Literal["practice", "exam"] = "practice"
    max_hint_quota_override: int | None = Field(default=None, ge=0, le=3)
    cooldown_seconds_override: int | None = Field(default=None, ge=0, le=3600)
    due_at: datetime | None = None
    resource_url: str | None = Field(default=None, max_length=500)
    is_published: bool = True
    items: list[AssignmentItemInput] = Field(default_factory=list)


class AssignmentPolicyUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mode: Literal["practice", "exam"] | None = None
    max_hint_quota_override: int | None = Field(default=None, ge=0, le=3)
    cooldown_seconds_override: int | None = Field(default=None, ge=0, le=3600)
    is_published: bool | None = None
    due_at: datetime | None = None
    resource_url: str | None = Field(default=None, max_length=500)


class StudentCsvImportRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    csv_text: str = Field(min_length=1, max_length=500_000)


class InstructorTestCaseInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    args: list[Any]
    expected: Any
    is_public: bool = False
    purpose: str = Field(default="Kiểm thử chức năng", max_length=300)


class InstructorProblemCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_key: str = Field(min_length=2, max_length=40, pattern=r"^[A-Za-z0-9_-]+$")
    slug: str = Field(min_length=2, max_length=120, pattern=r"^[a-z0-9-]+$")
    title: str = Field(min_length=3, max_length=200)
    statement: str = Field(min_length=10, max_length=5000)
    constraints_text: str = Field(default="", max_length=2000)
    io_mode: Literal["function", "stdio"] = "function"
    function_name: str = Field(default="solve", min_length=1, max_length=100)
    function_signature: str = Field(default="solve(x)", min_length=1, max_length=250)
    reference_code: str = Field(min_length=1, max_length=20_000)
    starter_code: str | None = Field(default=None, max_length=20_000)
    difficulty_level: Literal["L1", "L2", "L3", "L4"] = "L1"
    exercise_type: Literal["coding", "debugging", "parsons"] = "coding"
    topic_slug: str = Field(default="loops-conditions", max_length=60)
    xp_reward: int = Field(default=100, ge=10, le=500)
    estimated_minutes: int = Field(default=10, ge=1, le=120)
    lesson_summary: str = Field(default="", max_length=2000)
    max_hint_quota_override: int | None = Field(default=None, ge=0, le=3)
    external_resource_url: str | None = Field(default=None, max_length=500)
    tests: list[InstructorTestCaseInput] = Field(min_length=1, max_length=30)


class EscalationResolveRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    instructor_reply: str = Field(min_length=3, max_length=2000)

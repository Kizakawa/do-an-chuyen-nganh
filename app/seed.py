from datetime import UTC, datetime, timedelta
import sys

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import Assignment, AssignmentProblem, Problem, Student, TestCase
from app.problems.catalog import ALL_PROBLEMS


DEFAULT_WEEKLY_ASSIGNMENTS = [
    {
        "slug": "week-1-io-branching",
        "title": "Tuần 1 · Vào/Ra chuẩn (stdin/stdout) & Rẽ nhánh",
        "description": (
            "Làm quen lệnh input()/print(), xử lý điều kiện biên, vòng lặp tích lũy "
            "và thử sức dạng bài Sắp xếp khối (Parsons) / Săn lỗi đầu tiên."
        ),
        "week_number": 1,
        "mode": "practice",
        "max_hint_quota_override": 3,
        "cooldown_seconds_override": None,
        "days_until_due": 7,
        "resource_url": "https://docs.python.org/3/tutorial/controlflow.html",
        "problem_keys": ["IO01", "IO02", "PS01", "D01", "P01", "P02"],
    },
    {
        "slug": "week-2-strings-lists",
        "title": "Tuần 2 · Chuỗi ký tự & Danh sách",
        "description": (
            "Thực hành chuẩn hóa dữ liệu văn bản, xử lý dãy số từ stdin, "
            "tìm cực đại với số âm và tránh lỗi xóa phần tử khi đang duyệt list."
        ),
        "week_number": 2,
        "mode": "practice",
        "max_hint_quota_override": 3,
        "cooldown_seconds_override": None,
        "days_until_due": 14,
        "resource_url": "https://docs.python.org/3/tutorial/introduction.html#lists",
        "problem_keys": ["IO03", "IO04", "P03", "P04", "P05", "D02", "P16"],
    },
    {
        "slug": "week-3-dict-math",
        "title": "Tuần 3 · Thuật toán số, Set & Dictionary",
        "description": (
            "Tư duy số học (giai thừa, nguyên tố), tra cứu O(1) với set/dict, "
            "đếm tần suất ký tự và sửa thuật toán tìm kiếm nhị phân."
        ),
        "week_number": 3,
        "mode": "practice",
        "max_hint_quota_override": 2,
        "cooldown_seconds_override": None,
        "days_until_due": 21,
        "resource_url": "https://docs.python.org/3/tutorial/datastructures.html#dictionaries",
        "problem_keys": ["P06", "P08", "P10", "P14", "PS02", "D03"],
    },
    {
        "slug": "week-4-midterm-exam",
        "title": "Tuần 4 · Kiểm tra Thực hành Giữa kỳ (Tắt AI)",
        "description": (
            "Bài đánh giá định kỳ mô phỏng thi phòng máy. "
            "Chế độ Kiểm tra tự động TẮT trợ giảng AI để đảm bảo tính trung thực kết quả."
        ),
        "week_number": 4,
        "mode": "exam",
        "max_hint_quota_override": 0,
        "cooldown_seconds_override": None,
        "days_until_due": 28,
        "resource_url": None,
        "problem_keys": ["P11", "P12", "P20"],
    },
]


def seed_problem(db: Session, data: dict) -> Problem:
    problem_values = {
        key: value
        for key, value in data.items()
        if key not in {"tests", "wrong_samples"}
    }
    pedagogical_update_fields = (
        "difficulty_level",
        "exercise_type",
        "topic_slug",
        "bloom_level",
        "xp_reward",
        "estimated_minutes",
        "curriculum_order",
        "lesson_summary",
        "starter_code",
        "exercise_config",
        "io_mode",
        "max_hint_quota_override",
        "external_resource_url",
    )
    statement = insert(Problem).values(**problem_values)
    problem_id = db.execute(
        statement.on_conflict_do_update(
            index_elements=[Problem.slug],
            set_={
                field: statement.excluded[field]
                for field in pedagogical_update_fields
                if field in problem_values
            },
        ).returning(Problem.id)
    ).scalar_one()

    for test in data["tests"]:
        values = {
            "problem_id": problem_id,
            "test_version": data["test_version"],
            "test_index": test["test_index"],
            "arguments_json": test["args"],
            "expected_json": test["expected"],
            "is_public": test["is_public"],
            "purpose": test["purpose"],
        }
        test_statement = (
            insert(TestCase)
            .values(**values)
            .on_conflict_do_nothing(constraint="uq_test_case_problem_version_index")
        )
        db.execute(test_statement)

    return db.execute(select(Problem).where(Problem.id == problem_id)).scalar_one()


def seed_assignments(
    db: Session, *, instructor_id: int | None, problems_by_key: dict[str, Problem]
) -> None:
    now = datetime.now(UTC)
    for spec in DEFAULT_WEEKLY_ASSIGNMENTS:
        stmt = (
            insert(Assignment)
            .values(
                slug=spec["slug"],
                title=spec["title"],
                description=spec["description"],
                week_number=spec["week_number"],
                mode=spec["mode"],
                max_hint_quota_override=spec["max_hint_quota_override"],
                cooldown_seconds_override=spec["cooldown_seconds_override"],
                due_at=now + timedelta(days=spec["days_until_due"]),
                resource_url=spec["resource_url"],
                is_published=True,
                created_by_id=instructor_id,
            )
            .on_conflict_do_nothing(index_elements=[Assignment.slug])
            .returning(Assignment.id)
        )
        assignment_id = db.execute(stmt).scalar_one_or_none()
        if assignment_id is None:
            assignment_id = db.scalar(
                select(Assignment.id).where(Assignment.slug == spec["slug"])
            )
        if assignment_id is None:
            continue

        for order_idx, pkey in enumerate(spec["problem_keys"], start=1):
            prob = problems_by_key.get(pkey)
            if prob is None:
                continue
            db.execute(
                insert(AssignmentProblem)
                .values(
                    assignment_id=assignment_id,
                    problem_id=prob.id,
                    order_index=order_idx,
                    points=10,
                )
                .on_conflict_do_nothing()
            )


def seed_all(db: Session) -> None:
    roster = [
        {
            "login_name": "gv01",
            "full_name": "Giảng viên Phụ trách",
            "role": "instructor",
            "class_name": "GV-CNTT",
        },
        {
            "login_name": "demo",
            "full_name": "Sinh viên Demo",
            "role": "student",
            "class_name": "KTPM-K18",
        },
        *(
            {
                "login_name": f"sv{i:02d}",
                "full_name": f"Sinh viên {i:02d}",
                "role": "student",
                "class_name": "KTPM-K18",
            }
            for i in range(1, 51)
        ),
    ]
    student_stmt = insert(Student).values(roster)
    db.execute(student_stmt.on_conflict_do_nothing(index_elements=[Student.login_name]))

    instructor_id = db.scalar(select(Student.id).where(Student.login_name == "gv01"))
    problems_by_key: dict[str, Problem] = {}
    for problem_data in ALL_PROBLEMS:
        seeded = seed_problem(db, problem_data)
        problems_by_key[seeded.source_key] = seeded

    seed_assignments(db, instructor_id=instructor_id, problems_by_key=problems_by_key)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    with SessionLocal.begin() as db:
        seed_all(db)
    total_tests = sum(len(item["tests"]) for item in ALL_PROBLEMS)
    print(
        f"Seed hoàn tất: {len(ALL_PROBLEMS)} bài tập (gồm stdin/stdout IO01–IO04), "
        f"{total_tests} test, 4 bài tập tuần (3 luyện tập + 1 kiểm tra tắt AI) "
        "và 52 tài khoản (gv01 + demo + sv01..sv50)."
    )


if __name__ == "__main__":
    main()

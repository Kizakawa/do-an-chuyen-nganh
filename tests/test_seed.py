from sqlalchemy import func, select

from app.database import SessionLocal
from app.models import Assignment, Problem, Student, TestCase
from app.seed import seed_all


def test_seed_is_idempotent(clean_database: None) -> None:
    with SessionLocal.begin() as db:
        seed_all(db)
    with SessionLocal.begin() as db:
        seed_all(db)

    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Problem)) == 36
        assert db.scalar(select(func.count()).select_from(TestCase)) == 288
        assert db.scalar(select(func.count()).select_from(Student)) == 52
        assert db.scalar(select(func.count()).select_from(Assignment)) == 4
        gv = db.scalar(select(Student).where(Student.login_name == "gv01"))
        assert gv is not None and gv.role == "instructor"
        problem = db.scalar(select(Problem).where(Problem.slug == "p01-sum-numbers"))
        assert problem is not None
        assert problem.source_name == "self_authored"
        assert problem.function_name == "sum_numbers"
        assert problem.difficulty_level == "L1"
        assert problem.exercise_type == "coding"
        assert problem.io_mode == "function"
        io01 = db.scalar(select(Problem).where(Problem.slug == "io01-sum-diff-prod"))
        assert io01 is not None and io01.io_mode == "stdio"

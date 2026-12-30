"""Add composite indexes for 50-student classroom load queries on submission and test_result.

Revision ID: 20261110_0009
Revises: 20261110_0008
"""

from collections.abc import Sequence

from alembic import op


revision: str = "20261110_0009"
down_revision: str | None = "20261110_0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_index(
        "ix_submission_student_problem",
        "submission",
        ["student_id", "problem_id"],
    )
    op.create_index(
        "ix_test_result_run_status",
        "test_result",
        ["grading_run_id", "status"],
    )


def downgrade() -> None:
    op.drop_index("ix_test_result_run_status", table_name="test_result")
    op.drop_index("ix_submission_student_problem", table_name="submission")

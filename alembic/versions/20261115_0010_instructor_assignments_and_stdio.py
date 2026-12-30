"""Add instructor role, weekly assignments, help escalations, hint feedback and stdio mode.

Revision ID: 20261115_0010
Revises: 20261110_0009
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20261115_0010"
down_revision: str | None = "20261110_0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # 1. Student: role, full_name, class_name
    op.add_column(
        "student",
        sa.Column("full_name", sa.String(length=150), server_default="", nullable=False),
    )
    op.add_column(
        "student",
        sa.Column("role", sa.String(length=20), server_default="student", nullable=False),
    )
    op.add_column(
        "student",
        sa.Column("class_name", sa.String(length=80), server_default="KTPM-K18", nullable=False),
    )
    op.create_check_constraint(
        "ck_student_valid_student_role",
        "student",
        "role IN ('student', 'instructor')",
    )
    op.create_index("ix_student_role", "student", ["role"])

    # 2. Problem: io_mode, max_hint_quota_override, external_resource_url
    op.add_column(
        "problem",
        sa.Column("io_mode", sa.String(length=20), server_default="function", nullable=False),
    )
    op.add_column(
        "problem",
        sa.Column("max_hint_quota_override", sa.Integer(), nullable=True),
    )
    op.add_column(
        "problem",
        sa.Column("external_resource_url", sa.String(length=500), nullable=True),
    )
    op.create_check_constraint(
        "ck_problem_valid_io_mode",
        "problem",
        "io_mode IN ('function', 'stdio')",
    )
    op.create_check_constraint(
        "ck_problem_valid_max_hint_quota_override",
        "problem",
        "max_hint_quota_override IS NULL OR (max_hint_quota_override >= 0 AND max_hint_quota_override <= 3)",
    )
    op.create_index("ix_problem_io_mode", "problem", ["io_mode"])

    # 3. HintRequest: student_rating, student_feedback
    op.add_column(
        "hint_request",
        sa.Column("student_rating", sa.String(length=20), nullable=True),
    )
    op.add_column(
        "hint_request",
        sa.Column("student_feedback", sa.String(length=500), nullable=True),
    )
    op.create_check_constraint(
        "ck_hint_request_valid_student_rating",
        "hint_request",
        "student_rating IS NULL OR student_rating IN ('helpful', 'unhelpful')",
    )

    # 4. Assignment
    op.create_table(
        "assignment",
        sa.Column("id", sa.BigInteger(), sa.Identity(), nullable=False),
        sa.Column("slug", sa.String(length=120), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), server_default="", nullable=False),
        sa.Column("week_number", sa.Integer(), server_default="1", nullable=False),
        sa.Column("mode", sa.String(length=20), server_default="practice", nullable=False),
        sa.Column("max_hint_quota_override", sa.Integer(), nullable=True),
        sa.Column("cooldown_seconds_override", sa.Integer(), nullable=True),
        sa.Column("due_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("resource_url", sa.String(length=500), nullable=True),
        sa.Column("is_published", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("created_by_id", sa.BigInteger(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("week_number >= 1", name="ck_assignment_positive_week_number"),
        sa.CheckConstraint(
            "mode IN ('practice', 'exam')", name="ck_assignment_valid_assignment_mode"
        ),
        sa.CheckConstraint(
            "max_hint_quota_override IS NULL OR (max_hint_quota_override >= 0 AND max_hint_quota_override <= 3)",
            name="ck_assignment_valid_max_hint_quota_override",
        ),
        sa.CheckConstraint(
            "cooldown_seconds_override IS NULL OR cooldown_seconds_override >= 0",
            name="ck_assignment_nonnegative_cooldown_override",
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"],
            ["student.id"],
            name="fk_assignment_created_by_id_student",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_assignment"),
        sa.UniqueConstraint("slug", name="uq_assignment_slug"),
    )

    # 5. AssignmentProblem
    op.create_table(
        "assignment_problem",
        sa.Column("assignment_id", sa.BigInteger(), nullable=False),
        sa.Column("problem_id", sa.BigInteger(), nullable=False),
        sa.Column("order_index", sa.Integer(), server_default="1", nullable=False),
        sa.Column("points", sa.Integer(), server_default="10", nullable=False),
        sa.CheckConstraint("points > 0", name="ck_assignment_problem_positive_points"),
        sa.ForeignKeyConstraint(
            ["assignment_id"],
            ["assignment.id"],
            name="fk_assignment_problem_assignment_id_assignment",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["problem_id"],
            ["problem.id"],
            name="fk_assignment_problem_problem_id_problem",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("assignment_id", "problem_id", name="pk_assignment_problem"),
    )

    # 6. HelpEscalation
    op.create_table(
        "help_escalation",
        sa.Column("id", sa.BigInteger(), sa.Identity(), nullable=False),
        sa.Column("student_id", sa.BigInteger(), nullable=False),
        sa.Column("problem_id", sa.BigInteger(), nullable=False),
        sa.Column("submission_id", sa.BigInteger(), nullable=True),
        sa.Column("student_note", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=20), server_default="open", nullable=False),
        sa.Column("instructor_reply", sa.Text(), nullable=True),
        sa.Column("resolved_by_id", sa.BigInteger(), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "status IN ('open', 'resolved')",
            name="ck_help_escalation_valid_escalation_status",
        ),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["student.id"],
            name="fk_help_escalation_student_id_student",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["problem_id"],
            ["problem.id"],
            name="fk_help_escalation_problem_id_problem",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["submission_id"],
            ["submission.id"],
            name="fk_help_escalation_submission_id_submission",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["resolved_by_id"],
            ["student.id"],
            name="fk_help_escalation_resolved_by_id_student",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_help_escalation"),
    )
    op.create_index("ix_help_escalation_student_id", "help_escalation", ["student_id"])
    op.create_index("ix_help_escalation_problem_id", "help_escalation", ["problem_id"])
    op.create_index("ix_help_escalation_status", "help_escalation", ["status"])


def downgrade() -> None:
    op.drop_index("ix_help_escalation_status", table_name="help_escalation")
    op.drop_index("ix_help_escalation_problem_id", table_name="help_escalation")
    op.drop_index("ix_help_escalation_student_id", table_name="help_escalation")
    op.drop_table("help_escalation")

    op.drop_table("assignment_problem")
    op.drop_table("assignment")

    op.drop_constraint(
        "ck_hint_request_valid_student_rating", "hint_request", type_="check"
    )
    op.drop_column("hint_request", "student_feedback")
    op.drop_column("hint_request", "student_rating")

    op.drop_index("ix_problem_io_mode", table_name="problem")
    op.drop_constraint(
        "ck_problem_valid_max_hint_quota_override", "problem", type_="check"
    )
    op.drop_constraint("ck_problem_valid_io_mode", "problem", type_="check")
    op.drop_column("problem", "external_resource_url")
    op.drop_column("problem", "max_hint_quota_override")
    op.drop_column("problem", "io_mode")

    op.drop_index("ix_student_role", table_name="student")
    op.drop_constraint("ck_student_valid_student_role", "student", type_="check")
    op.drop_column("student", "class_name")
    op.drop_column("student", "role")
    op.drop_column("student", "full_name")

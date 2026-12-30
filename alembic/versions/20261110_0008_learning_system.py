"""Add multi-level learning metadata, placement diagnostic and concept check attempts.

Revision ID: 20261110_0008
Revises: 20261104_0007
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "20261110_0008"
down_revision: str | None = "20261104_0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "problem",
        sa.Column("difficulty_level", sa.String(length=10), server_default="L1", nullable=False),
    )
    op.add_column(
        "problem",
        sa.Column("exercise_type", sa.String(length=20), server_default="coding", nullable=False),
    )
    op.add_column(
        "problem",
        sa.Column(
            "topic_slug",
            sa.String(length=60),
            server_default="loops-conditions",
            nullable=False,
        ),
    )
    op.add_column(
        "problem",
        sa.Column("bloom_level", sa.String(length=30), server_default="apply", nullable=False),
    )
    op.add_column(
        "problem",
        sa.Column("xp_reward", sa.Integer(), server_default="100", nullable=False),
    )
    op.add_column(
        "problem",
        sa.Column("estimated_minutes", sa.Integer(), server_default="10", nullable=False),
    )
    op.add_column(
        "problem",
        sa.Column("curriculum_order", sa.Integer(), server_default="100", nullable=False),
    )
    op.add_column(
        "problem",
        sa.Column("lesson_summary", sa.Text(), server_default="", nullable=False),
    )
    op.add_column(
        "problem",
        sa.Column("starter_code", sa.Text(), nullable=True),
    )
    op.add_column(
        "problem",
        sa.Column(
            "exercise_config",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
    )

    op.create_check_constraint(
        "ck_problem_valid_difficulty_level",
        "problem",
        "difficulty_level IN ('L1', 'L2', 'L3', 'L4')",
    )
    op.create_check_constraint(
        "ck_problem_valid_exercise_type",
        "problem",
        "exercise_type IN ('coding', 'debugging', 'parsons')",
    )
    op.create_check_constraint(
        "ck_problem_positive_xp_reward",
        "problem",
        "xp_reward > 0",
    )
    op.create_check_constraint(
        "ck_problem_positive_estimated_minutes",
        "problem",
        "estimated_minutes > 0",
    )
    op.create_index("ix_problem_difficulty_level", "problem", ["difficulty_level"])
    op.create_index("ix_problem_exercise_type", "problem", ["exercise_type"])
    op.create_index("ix_problem_topic_slug", "problem", ["topic_slug"])

    op.create_table(
        "placement_attempt",
        sa.Column("id", sa.BigInteger(), sa.Identity(), nullable=False),
        sa.Column("student_id", sa.BigInteger(), nullable=False),
        sa.Column("total_score", sa.Integer(), nullable=False),
        sa.Column("max_score", sa.Integer(), nullable=False),
        sa.Column("assessed_level", sa.String(length=10), nullable=False),
        sa.Column(
            "topic_scores_json",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "answers_json",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "assessed_level IN ('L1', 'L2', 'L3', 'L4')",
            name="ck_placement_attempt_valid_assessed_level",
        ),
        sa.CheckConstraint(
            "total_score >= 0",
            name="ck_placement_attempt_nonnegative_total_score",
        ),
        sa.CheckConstraint(
            "max_score > 0",
            name="ck_placement_attempt_positive_max_score",
        ),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["student.id"],
            name="fk_placement_attempt_student_id_student",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_placement_attempt"),
    )
    op.create_index(
        "ix_placement_attempt_student_id", "placement_attempt", ["student_id"]
    )
    op.create_index(
        "ix_placement_attempt_student_created",
        "placement_attempt",
        ["student_id", "created_at"],
    )

    op.create_table(
        "concept_attempt",
        sa.Column("id", sa.BigInteger(), sa.Identity(), nullable=False),
        sa.Column("student_id", sa.BigInteger(), nullable=False),
        sa.Column("module_key", sa.String(length=60), nullable=False),
        sa.Column("difficulty_level", sa.String(length=10), nullable=False),
        sa.Column("topic_slug", sa.String(length=60), nullable=False),
        sa.Column("score", sa.Integer(), nullable=False),
        sa.Column("max_score", sa.Integer(), nullable=False),
        sa.Column("passed", sa.Boolean(), server_default="false", nullable=False),
        sa.Column(
            "answers_json",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "difficulty_level IN ('L1', 'L2', 'L3', 'L4')",
            name="ck_concept_attempt_valid_difficulty_level",
        ),
        sa.CheckConstraint(
            "score >= 0",
            name="ck_concept_attempt_nonnegative_score",
        ),
        sa.CheckConstraint(
            "max_score > 0",
            name="ck_concept_attempt_positive_max_score",
        ),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["student.id"],
            name="fk_concept_attempt_student_id_student",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_concept_attempt"),
    )
    op.create_index("ix_concept_attempt_student_id", "concept_attempt", ["student_id"])
    op.create_index(
        "ix_concept_attempt_student_module_created",
        "concept_attempt",
        ["student_id", "module_key", "created_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_concept_attempt_student_module_created", table_name="concept_attempt")
    op.drop_index("ix_concept_attempt_student_id", table_name="concept_attempt")
    op.drop_table("concept_attempt")

    op.drop_index("ix_placement_attempt_student_created", table_name="placement_attempt")
    op.drop_index("ix_placement_attempt_student_id", table_name="placement_attempt")
    op.drop_table("placement_attempt")

    op.drop_index("ix_problem_topic_slug", table_name="problem")
    op.drop_index("ix_problem_exercise_type", table_name="problem")
    op.drop_index("ix_problem_difficulty_level", table_name="problem")
    op.drop_constraint("ck_problem_positive_estimated_minutes", "problem", type_="check")
    op.drop_constraint("ck_problem_positive_xp_reward", "problem", type_="check")
    op.drop_constraint("ck_problem_valid_exercise_type", "problem", type_="check")
    op.drop_constraint("ck_problem_valid_difficulty_level", "problem", type_="check")

    op.drop_column("problem", "exercise_config")
    op.drop_column("problem", "starter_code")
    op.drop_column("problem", "lesson_summary")
    op.drop_column("problem", "curriculum_order")
    op.drop_column("problem", "estimated_minutes")
    op.drop_column("problem", "xp_reward")
    op.drop_column("problem", "bloom_level")
    op.drop_column("problem", "topic_slug")
    op.drop_column("problem", "exercise_type")
    op.drop_column("problem", "difficulty_level")

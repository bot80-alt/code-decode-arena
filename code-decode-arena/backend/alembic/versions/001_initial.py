"""Initial schema

Revision ID: 001_initial
Revises:
Create Date: 2026-07-30
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("role", sa.Enum("participant", "admin", name="user_role"), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "contests",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("duration_minutes", sa.Integer()),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("rules_json", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True)),
    )

    op.create_table(
        "rounds",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("contest_id", sa.Integer(), sa.ForeignKey("contests.id", ondelete="CASCADE")),
        sa.Column("number", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("max_attempts_note", sa.Text()),
        sa.UniqueConstraint("contest_id", "number", name="uq_round_contest_number"),
    )
    op.create_index("ix_rounds_contest_id", "rounds", ["contest_id"])

    difficulty = sa.Enum(
        "easy",
        "medium",
        "advanced_medium",
        "hard_medium",
        "easy_medium",
        "hard",
        name="difficulty",
    )
    op.create_table(
        "questions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("round_id", sa.Integer(), sa.ForeignKey("rounds.id", ondelete="CASCADE")),
        sa.Column("number", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(300), nullable=False),
        sa.Column("difficulty", difficulty, nullable=False),
        sa.Column("difficulty_label", sa.String(100)),
        sa.Column("scenario", sa.Text()),
        sa.Column("problem_statement", sa.Text()),
        sa.Column("input_description", sa.Text()),
        sa.Column("requirements", sa.Text()),
        sa.Column("constraints_text", sa.Text()),
        sa.Column("rules_text", sa.Text()),
        sa.Column("expected_output_format", sa.Text()),
        sa.Column("input_format", sa.Text(), nullable=True),
        sa.Column("time_limit_ms", sa.Integer()),
        sa.Column("memory_limit_mb", sa.Integer()),
        sa.Column("points", sa.Integer()),
        sa.Column("reference_solution", sa.Text(), nullable=True),
        sa.Column("reference_algorithm", sa.Text(), nullable=True),
        sa.Column("judge_config_json", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_questions_round_id", "questions", ["round_id"])
    op.create_index("ix_questions_round_number", "questions", ["round_id", "number"])

    op.create_table(
        "test_cases",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("question_id", sa.Integer(), sa.ForeignKey("questions.id", ondelete="CASCADE")),
        sa.Column("name", sa.String(120)),
        sa.Column("input_data", sa.Text()),
        sa.Column("expected_output", sa.Text()),
        sa.Column("is_hidden", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("is_sample", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("order_index", sa.Integer()),
    )
    op.create_index("ix_test_cases_question_id", "test_cases", ["question_id"])
    op.create_index("ix_test_cases_question_visible", "test_cases", ["question_id", "is_hidden"])

    language = sa.Enum("python", "cpp", "java", name="language")
    submission_status = sa.Enum(
        "PENDING",
        "RUNNING",
        "ACCEPTED",
        "WRONG_ANSWER",
        "COMPILATION_ERROR",
        "TIME_LIMIT_EXCEEDED",
        "MEMORY_LIMIT_EXCEEDED",
        "RUNTIME_ERROR",
        "SYSTEM_ERROR",
        name="submission_status",
    )
    result_status = sa.Enum(
        "PENDING",
        "RUNNING",
        "ACCEPTED",
        "WRONG_ANSWER",
        "COMPILATION_ERROR",
        "TIME_LIMIT_EXCEEDED",
        "MEMORY_LIMIT_EXCEEDED",
        "RUNTIME_ERROR",
        "SYSTEM_ERROR",
        name="submission_result_status",
    )

    op.create_table(
        "submissions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE")),
        sa.Column("question_id", sa.Integer(), sa.ForeignKey("questions.id", ondelete="CASCADE")),
        sa.Column("language", language, nullable=False),
        sa.Column("source_code", sa.Text(), nullable=False),
        sa.Column("status", submission_status),
        sa.Column("is_official", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("score_awarded", sa.Integer()),
        sa.Column("compile_output", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_submissions_user_id", "submissions", ["user_id"])
    op.create_index("ix_submissions_question_id", "submissions", ["question_id"])
    op.create_index("ix_submissions_user_question", "submissions", ["user_id", "question_id"])
    op.create_index("ix_submissions_created", "submissions", ["created_at"])

    op.create_table(
        "submission_results",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("submission_id", sa.Integer(), sa.ForeignKey("submissions.id", ondelete="CASCADE")),
        sa.Column("test_case_id", sa.Integer(), sa.ForeignKey("test_cases.id", ondelete="SET NULL"), nullable=True),
        sa.Column("status", result_status),
        sa.Column("stdout", sa.Text()),
        sa.Column("stderr", sa.Text()),
        sa.Column("time_ms", sa.Integer(), nullable=True),
    )
    op.create_index("ix_submission_results_submission_id", "submission_results", ["submission_id"])

    op.create_table(
        "scores",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE")),
        sa.Column("question_id", sa.Integer(), sa.ForeignKey("questions.id", ondelete="CASCADE")),
        sa.Column("best_score", sa.Integer()),
        sa.Column("attempts", sa.Integer()),
        sa.Column("solved", sa.Boolean()),
        sa.Column("last_status", sa.String(40)),
        sa.Column("updated_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("user_id", "question_id", name="uq_score_user_question"),
    )
    op.create_index("ix_scores_user_id", "scores", ["user_id"])
    op.create_index("ix_scores_question_id", "scores", ["question_id"])

    op.create_table(
        "leaderboard_entries",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("contest_id", sa.Integer(), sa.ForeignKey("contests.id", ondelete="CASCADE")),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE")),
        sa.Column("total_score", sa.Integer()),
        sa.Column("solved_count", sa.Integer()),
        sa.Column("accuracy", sa.Float()),
        sa.Column("rank", sa.Integer(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("contest_id", "user_id", name="uq_leaderboard_contest_user"),
    )
    op.create_index("ix_leaderboard_entries_contest_id", "leaderboard_entries", ["contest_id"])
    op.create_index("ix_leaderboard_entries_user_id", "leaderboard_entries", ["user_id"])
    op.create_index("ix_leaderboard_rank", "leaderboard_entries", ["contest_id", "total_score", "solved_count"])

    op.create_table(
        "refresh_tokens",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE")),
        sa.Column("jti", sa.String(64), nullable=False),
        sa.Column("token_hash", sa.String(255), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("replaced_by", sa.String(64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_refresh_tokens_user_id", "refresh_tokens", ["user_id"])
    op.create_index("ix_refresh_tokens_jti", "refresh_tokens", ["jti"], unique=True)

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("action", sa.String(120), nullable=False),
        sa.Column("resource_type", sa.String(80)),
        sa.Column("resource_id", sa.String(80)),
        sa.Column("detail", sa.Text()),
        sa.Column("ip_address", sa.String(64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_audit_logs_action", "audit_logs", ["action"])
    op.create_index("ix_audit_logs_created", "audit_logs", ["created_at"])


def downgrade() -> None:
    for table in [
        "audit_logs",
        "refresh_tokens",
        "leaderboard_entries",
        "scores",
        "submission_results",
        "submissions",
        "test_cases",
        "questions",
        "rounds",
        "contests",
        "users",
    ]:
        op.drop_table(table)
    for enum_name in [
        "submission_result_status",
        "submission_status",
        "language",
        "difficulty",
        "user_role",
    ]:
        sa.Enum(name=enum_name).drop(op.get_bind(), checkfirst=True)

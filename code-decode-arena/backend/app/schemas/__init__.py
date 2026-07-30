from datetime import datetime

from pydantic import BaseModel, EmailStr, Field

from app.models import Language, SubmissionStatus, UserRole


class RegisterRequest(BaseModel):
    email: EmailStr
    name: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: int
    email: EmailStr
    name: str
    role: UserRole

    model_config = {"from_attributes": True}


class TokenData(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class VisibleTestCaseOut(BaseModel):
    id: int
    name: str
    input_data: str
    expected_output: str
    order_index: int


class QuestionPublicOut(BaseModel):
    id: int
    round_id: int
    number: int
    title: str
    difficulty: str
    difficulty_label: str
    scenario: str
    problem_statement: str
    input_description: str
    requirements: str
    constraints_text: str
    rules_text: str
    expected_output_format: str
    input_format: str | None
    time_limit_ms: int
    memory_limit_mb: int
    points: int
    visible_test_cases: list[VisibleTestCaseOut] = []


class RoundOut(BaseModel):
    id: int
    number: int
    title: str
    description: str
    max_attempts_note: str
    question_count: int = 0


class ContestOut(BaseModel):
    id: int
    title: str
    description: str
    starts_at: datetime | None
    ends_at: datetime | None
    duration_minutes: int
    is_active: bool
    remaining_seconds: int | None = None


class DashboardOut(BaseModel):
    user: UserOut
    contest: ContestOut | None
    total_score: int
    rank: int | None
    accuracy: float
    solved_count: int
    remaining_seconds: int | None


class RunSubmitRequest(BaseModel):
    question_id: int
    language: Language
    source_code: str = Field(min_length=1, max_length=200_000)


class SubmissionOut(BaseModel):
    id: int
    question_id: int
    language: Language
    status: SubmissionStatus
    is_official: bool
    score_awarded: int
    compile_output: str
    created_at: datetime
    results: list[dict] = []


class LeaderboardRow(BaseModel):
    rank: int | None
    user_id: int
    name: str
    total_score: int
    solved_count: int
    accuracy: float


class TestCaseAdminIn(BaseModel):
    name: str = ""
    input_data: str = ""
    expected_output: str = ""
    is_hidden: bool = True
    is_sample: bool = False
    order_index: int = 0


class QuestionAdminUpdate(BaseModel):
    title: str | None = None
    input_format: str | None = None
    time_limit_ms: int | None = None
    memory_limit_mb: int | None = None
    points: int | None = None
    reference_solution: str | None = None
    reference_algorithm: str | None = None

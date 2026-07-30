from __future__ import annotations

from cda_judge import JudgeEngine, JudgeRequest, TestCaseInput
from cda_judge.statuses import SubmissionStatus as JudgeStatus

from app.core.config import settings
from app.models import SubmissionStatus, TestCase


def get_judge() -> JudgeEngine:
    return JudgeEngine(
        python_bin=settings.judge_python,
        gpp_bin=settings.judge_gpp,
        javac_bin=settings.judge_javac,
        java_bin=settings.judge_java,
        temp_dir=settings.judge_temp_dir or None,
    )


def map_status(s: JudgeStatus | str) -> SubmissionStatus:
    return SubmissionStatus(str(s))


def run_against_tests(
    *,
    language: str,
    source_code: str,
    test_cases: list[TestCase],
    time_limit_ms: int,
    memory_limit_mb: int,
):
    engine = get_judge()
    req = JudgeRequest(
        language=language,
        source_code=source_code,
        test_cases=[
            TestCaseInput(
                id=tc.id,
                input_data=tc.input_data,
                expected_output=tc.expected_output,
                is_sample=tc.is_sample or not tc.is_hidden,
            )
            for tc in test_cases
        ],
        time_limit_ms=time_limit_ms,
        memory_limit_mb=memory_limit_mb,
    )
    return engine.judge(req)

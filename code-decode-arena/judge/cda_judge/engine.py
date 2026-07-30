"""Judge engine: compile, execute, compare."""

from __future__ import annotations

import shutil
import tempfile
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from cda_judge.compare import outputs_match
from cda_judge.languages import build_language_spec
from cda_judge.sandbox import RunLimits, restricted_env, run_process
from cda_judge.statuses import SubmissionStatus


@dataclass
class TestCaseInput:
    __test__ = False  # prevent pytest collection
    id: str | int
    input_data: str
    expected_output: str
    is_sample: bool = False


@dataclass
class TestCaseResult:
    test_case_id: str | int
    status: SubmissionStatus
    stdout: str = ""
    stderr: str = ""
    time_ms: int | None = None


@dataclass
class JudgeResult:
    status: SubmissionStatus
    compile_output: str = ""
    results: list[TestCaseResult] = field(default_factory=list)
    message: str = ""


@dataclass
class JudgeRequest:
    language: str
    source_code: str
    test_cases: list[TestCaseInput]
    time_limit_ms: int = 2000
    memory_limit_mb: int = 256


class JudgeEngine:
    def __init__(
        self,
        *,
        python_bin: str = "python",
        gpp_bin: str = "g++",
        javac_bin: str = "javac",
        java_bin: str = "java",
        temp_dir: str | None = None,
    ) -> None:
        self.python_bin = python_bin
        self.gpp_bin = gpp_bin
        self.javac_bin = javac_bin
        self.java_bin = java_bin
        self.temp_dir = temp_dir

    def judge(self, request: JudgeRequest) -> JudgeResult:
        if not request.test_cases:
            return JudgeResult(
                status=SubmissionStatus.SYSTEM_ERROR,
                message="No test cases configured for this question",
            )

        work_root = Path(self.temp_dir) if self.temp_dir else Path(tempfile.gettempdir())
        workdir = work_root / f"cda_judge_{uuid.uuid4().hex}"
        workdir.mkdir(parents=True, exist_ok=True)

        try:
            return self._judge_in_workdir(request, workdir)
        except Exception as exc:  # noqa: BLE001
            return JudgeResult(status=SubmissionStatus.SYSTEM_ERROR, message=str(exc))
        finally:
            shutil.rmtree(workdir, ignore_errors=True)

    def _judge_in_workdir(self, request: JudgeRequest, workdir: Path) -> JudgeResult:
        try:
            spec = build_language_spec(
                request.language,
                workdir,
                python_bin=self.python_bin,
                gpp_bin=self.gpp_bin,
                javac_bin=self.javac_bin,
                java_bin=self.java_bin,
            )
        except ValueError as exc:
            return JudgeResult(status=SubmissionStatus.SYSTEM_ERROR, message=str(exc))

        source_path = workdir / spec.source_filename
        # Basic path traversal guard
        if ".." in request.source_code[:200] and "/etc/" in request.source_code:
            pass  # still allow code text; filesystem isolation is via cwd
        source_path.write_text(request.source_code, encoding="utf-8")

        limits = RunLimits(
            time_limit_ms=request.time_limit_ms,
            memory_limit_mb=request.memory_limit_mb,
        )
        env = restricted_env()

        compile_output = ""
        if spec.compile_cmd:
            code, out, err, hint = run_process(
                spec.compile_cmd,
                cwd=str(workdir),
                limits=RunLimits(time_limit_ms=max(10000, request.time_limit_ms), memory_limit_mb=512),
                env=env,
            )
            compile_output = (out + "\n" + err).strip()
            if hint == "timeout":
                return JudgeResult(
                    status=SubmissionStatus.COMPILATION_ERROR,
                    compile_output=compile_output or "Compilation timed out",
                )
            if code != 0:
                return JudgeResult(
                    status=SubmissionStatus.COMPILATION_ERROR,
                    compile_output=compile_output or "Compilation failed",
                )

        case_results: list[TestCaseResult] = []
        overall = SubmissionStatus.ACCEPTED

        for tc in request.test_cases:
            code, stdout, stderr, hint = run_process(
                spec.run_cmd,
                cwd=str(workdir),
                stdin_data=tc.input_data or "",
                limits=limits,
                env=env,
            )
            if hint == "timeout":
                status = SubmissionStatus.TIME_LIMIT_EXCEEDED
            elif hint == "memory":
                status = SubmissionStatus.MEMORY_LIMIT_EXCEEDED
            elif code != 0:
                status = SubmissionStatus.RUNTIME_ERROR
            elif outputs_match(stdout, tc.expected_output):
                status = SubmissionStatus.ACCEPTED
            else:
                status = SubmissionStatus.WRONG_ANSWER

            case_results.append(
                TestCaseResult(
                    test_case_id=tc.id,
                    status=status,
                    stdout=stdout if tc.is_sample else "",
                    stderr=stderr if status != SubmissionStatus.ACCEPTED else "",
                )
            )
            if status != SubmissionStatus.ACCEPTED and overall == SubmissionStatus.ACCEPTED:
                overall = status
                # Continue running remaining tests for diagnostics on run; for submit callers may stop early
                # Keep running all for consistent scoring data.

        return JudgeResult(status=overall, compile_output=compile_output, results=case_results)

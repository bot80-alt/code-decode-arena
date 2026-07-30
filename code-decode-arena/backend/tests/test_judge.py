"""Judge unit tests — no DB required."""

from cda_judge import JudgeEngine, JudgeRequest, TestCaseInput
from cda_judge.compare import normalize_output, outputs_match
from cda_judge.statuses import SubmissionStatus


def test_normalize_output():
    assert normalize_output("a  \r\nb\n\n") == "a\nb"
    assert outputs_match("hello\r\n", "hello\n")


def test_python_accepted():
    engine = JudgeEngine()
    result = engine.judge(
        JudgeRequest(
            language="python",
            source_code="print(int(input()) * 2)\n",
            test_cases=[TestCaseInput(id=1, input_data="21\n", expected_output="42\n", is_sample=True)],
            time_limit_ms=2000,
        )
    )
    assert result.status == SubmissionStatus.ACCEPTED


def test_python_wrong_answer():
    engine = JudgeEngine()
    result = engine.judge(
        JudgeRequest(
            language="python",
            source_code="print(0)\n",
            test_cases=[TestCaseInput(id=1, input_data="", expected_output="1\n", is_sample=True)],
        )
    )
    assert result.status == SubmissionStatus.WRONG_ANSWER


def test_python_tle():
    engine = JudgeEngine()
    result = engine.judge(
        JudgeRequest(
            language="python",
            source_code="while True:\n    pass\n",
            test_cases=[TestCaseInput(id=1, input_data="", expected_output="", is_sample=True)],
            time_limit_ms=500,
        )
    )
    assert result.status == SubmissionStatus.TIME_LIMIT_EXCEEDED


def test_cpp_compile_error():
    engine = JudgeEngine()
    result = engine.judge(
        JudgeRequest(
            language="cpp",
            source_code="int main( { return 0; }\n",
            test_cases=[TestCaseInput(id=1, input_data="", expected_output="", is_sample=True)],
        )
    )
    assert result.status == SubmissionStatus.COMPILATION_ERROR


def test_cpp_accepted():
    engine = JudgeEngine()
    result = engine.judge(
        JudgeRequest(
            language="cpp",
            source_code='#include <iostream>\nint main(){int x; std::cin>>x; std::cout<<x*2;}\n',
            test_cases=[TestCaseInput(id=1, input_data="3\n", expected_output="6", is_sample=True)],
        )
    )
    assert result.status == SubmissionStatus.ACCEPTED


def test_java_accepted():
    engine = JudgeEngine()
    result = engine.judge(
        JudgeRequest(
            language="java",
            source_code=(
                "import java.util.*;\n"
                "public class Main {\n"
                "  public static void main(String[] args){\n"
                "    Scanner sc=new Scanner(System.in);\n"
                "    System.out.print(sc.nextInt()*2);\n"
                "  }\n"
                "}\n"
            ),
            test_cases=[TestCaseInput(id=1, input_data="7\n", expected_output="14", is_sample=True)],
            time_limit_ms=5000,
        )
    )
    assert result.status == SubmissionStatus.ACCEPTED


def test_no_tests_system_error():
    engine = JudgeEngine()
    result = engine.judge(JudgeRequest(language="python", source_code="print(1)", test_cases=[]))
    assert result.status == SubmissionStatus.SYSTEM_ERROR

from app.models import Question, TestCase
from app.schemas import QuestionPublicOut, VisibleTestCaseOut


def question_to_public(q: Question, *, include_visible_tests: bool = True) -> QuestionPublicOut:
    visible: list[VisibleTestCaseOut] = []
    if include_visible_tests:
        for tc in sorted(q.test_cases, key=lambda t: t.order_index):
            if not tc.is_hidden:
                visible.append(
                    VisibleTestCaseOut(
                        id=tc.id,
                        name=tc.name,
                        input_data=tc.input_data,
                        expected_output=tc.expected_output,
                        order_index=tc.order_index,
                    )
                )
    return QuestionPublicOut(
        id=q.id,
        round_id=q.round_id,
        number=q.number,
        title=q.title,
        difficulty=q.difficulty.value,
        difficulty_label=q.difficulty_label,
        scenario=q.scenario,
        problem_statement=q.problem_statement,
        input_description=q.input_description,
        requirements=q.requirements,
        constraints_text=q.constraints_text,
        rules_text=q.rules_text,
        expected_output_format=q.expected_output_format,
        input_format=q.input_format,
        time_limit_ms=q.time_limit_ms,
        memory_limit_mb=q.memory_limit_mb,
        points=q.points,
        visible_test_cases=visible,
    )


def assert_no_private_leak(payload: dict) -> None:
    forbidden = {"reference_solution", "reference_algorithm", "judge_config_json", "expected_output"}
    # expected_output only forbidden for hidden tests; public payload uses visible_test_cases
    for key in forbidden:
        if key in payload and key != "expected_output":
            raise AssertionError(f"Private field leaked: {key}")

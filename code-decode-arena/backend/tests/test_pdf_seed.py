"""PDF parser smoke test (no database)."""

from app.scripts.seed_questions import extract_text, find_pdf, parse_questions


def test_pdf_parses_twenty_questions():
    qs = parse_questions(extract_text(find_pdf()))
    assert len(qs) == 20
    buckets = {q["bucket"] for q in qs}
    assert buckets == {"easy", "medium", "easy_medium", "hard"}
    for q in qs:
        assert q["title"]
        assert q["problem_statement"] or q["scenario"]
        assert q["input_format"] is None  # never invent I/O

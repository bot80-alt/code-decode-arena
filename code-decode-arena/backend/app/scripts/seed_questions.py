"""
Seed contest/rounds/questions from the official questions.pdf.

Does NOT invent stdin/stdout formats or test cases.
Preserves PDF wording; leaves input_format null for admin configuration.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

from pypdf import PdfReader
from sqlalchemy import select

from app.core.config import settings
from app.core.database import Base, SessionLocal, engine
from app.models import Contest, Difficulty, Question, Round
from app.services.auth_service import ensure_admin

ROOT = Path(__file__).resolve().parents[2]

PDF_CANDIDATES = [
    ROOT.parent / "database" / "questions.pdf",
    ROOT / ".." / "database" / "questions.pdf",
    Path(__file__).resolve().parents[3] / "database" / "questions.pdf",
    Path(__file__).resolve().parents[3] / "questions.pdf",
]


def find_pdf() -> Path:
    for p in PDF_CANDIDATES:
        p = p.resolve()
        if p.exists():
            return p
    raise FileNotFoundError("questions.pdf not found under database/ or monorepo root")


def extract_text(pdf_path: Path) -> str:
    reader = PdfReader(str(pdf_path))
    parts = []
    for page in reader.pages:
        parts.append(page.extract_text() or "")
    return "\n".join(parts)


def _slice_between(text: str, start: int, end: int) -> str:
    return text[start:end].strip()


def _section(block: str, names: list[str], stop_names: list[str]) -> str:
    """Extract text under a heading until the next known heading."""
    pattern = re.compile(
        rf"(?im)^(?:{'|'.join(re.escape(n) for n in names)})\s*$"
    )
    m = pattern.search(block)
    if not m:
        # try inline
        pattern2 = re.compile(
            rf"(?im)(?:{'|'.join(re.escape(n) for n in names)})\s*"
        )
        m = pattern2.search(block)
        if not m:
            return ""
    start = m.end()
    stop_pat = re.compile(
        rf"(?im)^(?:{'|'.join(re.escape(n) for n in stop_names)})\s*"
    )
    m2 = stop_pat.search(block, start)
    end = m2.start() if m2 else len(block)
    return block[start:end].strip()


HEAD_STOPS = [
    "Industry Scenario",
    "Scenario",
    "Problem Statement",
    "Constraints",
    "Key Constraints",
    "Rules:",
    "Rules",
    "Expected Output",
    "Output",
    "Output:",
    "Input:",
    "Input",
    "Difficulty:",
]


def parse_questions(text: str) -> list[dict]:
    """Parse all question blocks from PDF text into structured dicts."""
    questions: list[dict] = []

    # Normalize whitespace lightly
    text = text.replace("\u00a0", " ")

    # --- Easy 1-5 ---
    easy_pat = re.compile(r"(?m)^EASY\s+(\d+)\s*:\s*(.+)$")
    easy_matches = list(easy_pat.finditer(text))
    for i, m in enumerate(easy_matches):
        end = easy_matches[i + 1].start() if i + 1 < len(easy_matches) else None
        # Easy section ends at first numbered medium "1. Online Examination"
        if end is None:
            med = re.search(r"(?m)^\s*1\.\s+Online Examination", text[m.start() :])
            end = m.start() + med.start() if med else len(text)
        block = text[m.start() : end]
        title = m.group(2).strip()
        questions.append(
            _parse_block(
                block,
                number=int(m.group(1)),
                title=title,
                difficulty=Difficulty.EASY,
                difficulty_label="Easy",
                bucket="easy",
            )
        )

    # --- Medium set (1-5 after Easy) ---
    medium_headers = [
        (r"1\.\s+Online Examination Monitoring System", "Online Examination Monitoring System", Difficulty.MEDIUM, "Medium"),
        (r"2\.\s+Insurance Claim Risk Assessment", "Insurance Claim Risk Assessment", Difficulty.MEDIUM, "Medium"),
        (r"3\.\s+Airline Baggage Routing System", "Airline Baggage Routing System", Difficulty.ADVANCED_MEDIUM, "Advanced Medium"),
        (r"4\.\s+Smart Factory Production Scheduling", "Smart Factory Production Scheduling", Difficulty.ADVANCED_MEDIUM, "Advanced Medium"),
        (r"5\.\s+Telecom Network Fault Detection", "Telecom Network Fault Detection", Difficulty.HARD_MEDIUM, "Hard Medium"),
    ]
    med_positions = []
    for pat, title, diff, label in medium_headers:
        m = re.search(pat, text)
        if m:
            med_positions.append((m.start(), title, diff, label, m.end()))

    for i, (start, title, diff, label, _) in enumerate(med_positions):
        end = med_positions[i + 1][0] if i + 1 < len(med_positions) else None
        if end is None:
            # until Easy medium section
            nxt = re.search(r"Smart Hotel Room Allocation System", text[start:])
            end = start + nxt.start() if nxt else len(text)
        block = text[start:end]
        questions.append(
            _parse_block(
                block,
                number=i + 1,
                title=title,
                difficulty=diff,
                difficulty_label=label,
                bucket="medium",
            )
        )

    # --- Easy-medium set ---
    em_headers = [
        ("Smart Hotel Room Allocation System", Difficulty.EASY_MEDIUM, "Easy medium"),
        ("Hospital Appointment Scheduling System", Difficulty.EASY_MEDIUM, "Easy medium"),
        ("Smart Parking Violation Detection System", Difficulty.EASY_MEDIUM, "Easy medium"),
        ("E-Commerce Return Fraud Detection System", Difficulty.EASY_MEDIUM, "Easy medium"),
        ("ATM Cash Distribution Optimization System", Difficulty.EASY_MEDIUM, "Easy medium"),
    ]
    em_pos = []
    for title, diff, label in em_headers:
        m = re.search(re.escape(title), text)
        if m:
            em_pos.append((m.start(), title, diff, label))
    for i, (start, title, diff, label) in enumerate(em_pos):
        end = em_pos[i + 1][0] if i + 1 < len(em_pos) else None
        if end is None:
            nxt = re.search(r"HARD LEVEL", text[start:])
            end = start + nxt.start() if nxt else len(text)
        block = text[start:end]
        questions.append(
            _parse_block(
                block,
                number=i + 1,
                title=title,
                difficulty=diff,
                difficulty_label=label,
                bucket="easy_medium",
            )
        )

    # --- Hard 1-5 ---
    hard_headers = [
        ("AI-Based Financial Fraud Pattern", "AI-Based Financial Fraud Pattern Detection", Difficulty.HARD, "Hard"),
        ("Autonomous Vehicle Route Decision", "Autonomous Vehicle Route Decision Module", Difficulty.HARD, "Hard"),
        ("Global Supply Chain Risk Prediction", "Global Supply Chain Risk Prediction", Difficulty.HARD, "Hard"),
        ("Large-Scale Network Intrusion Detection", "Large-Scale Network Intrusion Detection", Difficulty.HARD, "Hard"),
        ("AI Medical Diagnosis Assistance Module", "AI Medical Diagnosis Assistance Module", Difficulty.HARD, "Hard"),
    ]
    hard_pos = []
    for needle, title, diff, label in hard_headers:
        m = re.search(re.escape(needle), text)
        if m:
            hard_pos.append((m.start(), title, diff, label))
    for i, (start, title, diff, label) in enumerate(hard_pos):
        end = hard_pos[i + 1][0] if i + 1 < len(hard_pos) else None
        if end is None:
            nxt = re.search(r"Hard Round Recommendation", text[start:])
            end = start + nxt.start() if nxt else len(text)
        block = text[start:end]
        questions.append(
            _parse_block(
                block,
                number=i + 1,
                title=title,
                difficulty=diff,
                difficulty_label=label,
                bucket="hard",
            )
        )

    return questions


def _parse_block(
    block: str,
    *,
    number: int,
    title: str,
    difficulty: Difficulty,
    difficulty_label: str,
    bucket: str,
) -> dict:
    scenario = _section(
        block,
        ["Industry Scenario", "Scenario"],
        ["Problem Statement", "Constraints", "Key Constraints", "Rules", "Output", "Expected Output"],
    )
    problem = _section(
        block,
        ["Problem Statement"],
        ["Constraints", "Key Constraints", "Rules", "Input:", "Input", "Output", "Expected Output"],
    )
    constraints = _section(
        block,
        ["Constraints", "Key Constraints"],
        ["Rules:", "Rules", "Output", "Expected Output", "Input:"],
    )
    rules = _section(
        block,
        ["Rules:", "Rules"],
        ["Output", "Expected Output", "Output:"],
    )
    expected = _section(
        block,
        ["Expected Output", "Output", "Output:"],
        ["EASY ", "Difficulty:", "Hard Round", "1.", "2.", "3.", "4.", "5."],
    )
    input_desc = _section(
        block,
        ["Input:", "Input"],
        ["Constraints", "Key Constraints", "Rules", "Output", "Expected Output", "Generate:"],
    )

    # Difficulty line inside block (preserve label if present)
    dm = re.search(r"Difficulty\s*:\s*(.+)", block)
    if dm:
        difficulty_label = dm.group(1).strip()

    return {
        "bucket": bucket,
        "number": number,
        "title": title,
        "difficulty": difficulty,
        "difficulty_label": difficulty_label,
        "scenario": scenario,
        "problem_statement": problem,
        "input_description": input_desc,
        "constraints_text": constraints,
        "rules_text": rules,
        "expected_output_format": expected,
        "input_format": None,  # PDF omits formal stdin spec — admin configurable
        "requirements": "",
    }


def seed() -> None:
    pdf = find_pdf()
    print(f"Reading PDF: {pdf}")
    text = extract_text(pdf)
    parsed = parse_questions(text)
    print(f"Parsed {len(parsed)} questions")
    if len(parsed) < 15:
        print("WARNING: fewer questions than expected; check PDF parsing")

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        ensure_admin(db)

        # Clear prior seed contest data (keep users)
        existing = db.scalars(select(Contest)).all()
        for c in existing:
            db.delete(c)
        db.commit()

        now = datetime.now(timezone.utc)
        hard_note = (
            "Hard Round Recommendation (from official PDF): "
            "For a 30-minute hard challenge, give students 5 questions and allow them to choose 1–2. "
            "These are not full projects; each is a real industry problem module."
        )
        contest = Contest(
            title="Code Decode Arena",
            description="Decode long industry/real-world scenarios. Languages: Python, C++, Java.",
            starts_at=now,
            ends_at=now + timedelta(minutes=settings.contest_duration_minutes),
            duration_minutes=settings.contest_duration_minutes,
            is_active=True,
            rules_json=json.dumps({"hard_round_choose": "1-2 of 5", "note": hard_note}),
        )
        db.add(contest)
        db.flush()

        round1 = Round(
            contest_id=contest.id,
            number=1,
            title="Round 1 — Easy + Medium",
            description="Easy, medium, advanced medium, hard medium, and easy-medium industry scenarios.",
        )
        round2 = Round(
            contest_id=contest.id,
            number=2,
            title="Round 2 — Hard",
            description=hard_note,
            max_attempts_note="Participants may choose 1–2 of the 5 hard questions (per official PDF recommendation).",
        )
        db.add_all([round1, round2])
        db.flush()

        # Assign sequential question numbers within rounds
        r1_num = 1
        r2_num = 1
        for item in parsed:
            if item["bucket"] == "hard":
                rnd = round2
                num = r2_num
                r2_num += 1
                points = 300
            else:
                rnd = round1
                num = r1_num
                r1_num += 1
                points = 100 if item["difficulty"] == Difficulty.EASY else 200

            q = Question(
                round_id=rnd.id,
                number=num,
                title=item["title"],
                difficulty=item["difficulty"],
                difficulty_label=item["difficulty_label"],
                scenario=item["scenario"],
                problem_statement=item["problem_statement"],
                input_description=item["input_description"],
                requirements=item["requirements"],
                constraints_text=item["constraints_text"],
                rules_text=item["rules_text"],
                expected_output_format=item["expected_output_format"],
                input_format=item["input_format"],
                time_limit_ms=settings.judge_default_time_limit_ms,
                memory_limit_mb=settings.judge_default_memory_limit_mb,
                points=points,
            )
            db.add(q)

        db.commit()
        print(f"Seeded contest id={contest.id}, round1 questions≈{r1_num-1}, round2≈{r2_num-1}")
        print("No test cases invented — configure via admin API.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.core.limiter import limit
from app.core.response import ok
from app.models import Question, Submission, SubmissionResult, SubmissionStatus, User
from app.schemas import RunSubmitRequest, SubmissionOut
from app.services.audit import write_audit
from app.services.judge_service import map_status, run_against_tests
from app.services.scoring import contest_is_open, get_active_contest, update_score_and_leaderboard

router = APIRouter(prefix="/submissions", tags=["submissions"])


def _serialize(sub: Submission) -> dict:
    return SubmissionOut(
        id=sub.id,
        question_id=sub.question_id,
        language=sub.language,
        status=sub.status,
        is_official=sub.is_official,
        score_awarded=sub.score_awarded,
        compile_output=sub.compile_output,
        created_at=sub.created_at,
        results=[
            {
                "test_case_id": r.test_case_id,
                "status": r.status.value,
                "stdout": r.stdout,
                "stderr": r.stderr,
            }
            for r in sub.results
        ],
    ).model_dump()


@router.post("/run")
@limit(settings.rate_limit_run)
def run_code(
    request: Request,
    body: RunSubmitRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    contest = get_active_contest(db)
    if not contest_is_open(contest):
        return {"success": False, "data": None, "error": {"code": "CONTEST_CLOSED", "message": "Contest is not open"}}

    q = db.scalar(
        select(Question).options(selectinload(Question.test_cases)).where(Question.id == body.question_id)
    )
    if not q:
        return {"success": False, "data": None, "error": {"code": "NOT_FOUND", "message": "Question not found"}}

    visible = [tc for tc in q.test_cases if not tc.is_hidden]
    sub = Submission(
        user_id=user.id,
        question_id=q.id,
        language=body.language,
        source_code=body.source_code,
        status=SubmissionStatus.RUNNING,
        is_official=False,
    )
    db.add(sub)
    db.commit()
    db.refresh(sub)

    if not visible:
        sub.status = SubmissionStatus.SYSTEM_ERROR
        sub.compile_output = "No visible test cases configured. Ask an admin to add sample tests."
        db.commit()
        write_audit(db, action="submission.run", user_id=user.id, resource_type="question", resource_id=str(q.id))
        db.commit()
        return ok(_serialize(sub))

    result = run_against_tests(
        language=body.language.value,
        source_code=body.source_code,
        test_cases=visible,
        time_limit_ms=q.time_limit_ms,
        memory_limit_mb=q.memory_limit_mb,
    )
    sub.status = map_status(result.status)
    sub.compile_output = result.compile_output or result.message
    for tr in result.results:
        db.add(
            SubmissionResult(
                submission_id=sub.id,
                test_case_id=int(tr.test_case_id) if tr.test_case_id is not None else None,
                status=map_status(tr.status),
                stdout=tr.stdout,
                stderr=tr.stderr,
            )
        )
    write_audit(db, action="submission.run", user_id=user.id, resource_type="submission", resource_id=str(sub.id))
    db.commit()
    db.refresh(sub)
    sub = db.scalar(
        select(Submission).options(selectinload(Submission.results)).where(Submission.id == sub.id)
    )
    return ok(_serialize(sub))


@router.post("/submit")
@limit(settings.rate_limit_submit)
def submit_code(
    request: Request,
    body: RunSubmitRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    contest = get_active_contest(db)
    if not contest_is_open(contest):
        return {"success": False, "data": None, "error": {"code": "CONTEST_CLOSED", "message": "Contest ended or not open"}}

    q = db.scalar(
        select(Question).options(selectinload(Question.test_cases)).where(Question.id == body.question_id)
    )
    if not q:
        return {"success": False, "data": None, "error": {"code": "NOT_FOUND", "message": "Question not found"}}

    # Prefer hidden tests; if none, use all (admin may only have samples yet)
    hidden = [tc for tc in q.test_cases if tc.is_hidden]
    tests = hidden if hidden else list(q.test_cases)

    sub = Submission(
        user_id=user.id,
        question_id=q.id,
        language=body.language,
        source_code=body.source_code,
        status=SubmissionStatus.RUNNING,
        is_official=True,
    )
    db.add(sub)
    db.commit()
    db.refresh(sub)

    if not tests:
        sub.status = SubmissionStatus.SYSTEM_ERROR
        sub.compile_output = "No test cases configured. Admin must add hidden tests before scoring."
        db.commit()
        return ok(_serialize(sub))

    result = run_against_tests(
        language=body.language.value,
        source_code=body.source_code,
        test_cases=tests,
        time_limit_ms=q.time_limit_ms,
        memory_limit_mb=q.memory_limit_mb,
    )
    sub.status = map_status(result.status)
    sub.compile_output = result.compile_output or result.message
    # Do not leak hidden stdout to participants
    for tr in result.results:
        db.add(
            SubmissionResult(
                submission_id=sub.id,
                test_case_id=int(tr.test_case_id) if tr.test_case_id is not None else None,
                status=map_status(tr.status),
                stdout="",
                stderr="" if map_status(tr.status).value == "ACCEPTED" else (tr.stderr[:500] if tr.stderr else ""),
            )
        )
    if sub.status == SubmissionStatus.ACCEPTED:
        sub.score_awarded = q.points

    db.commit()
    update_score_and_leaderboard(
        db,
        user_id=user.id,
        question_id=q.id,
        contest_id=contest.id,
        status=sub.status,
        points=q.points,
        is_official=True,
    )
    write_audit(db, action="submission.submit", user_id=user.id, resource_type="submission", resource_id=str(sub.id), detail=sub.status.value)
    db.commit()
    sub = db.scalar(
        select(Submission).options(selectinload(Submission.results)).where(Submission.id == sub.id)
    )
    return ok(_serialize(sub))


@router.get("")
def list_submissions(
    page: int = 1,
    page_size: int = 20,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.scalars(
        select(Submission)
        .options(selectinload(Submission.results))
        .where(Submission.user_id == user.id)
        .order_by(Submission.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return ok({"items": [_serialize(s) for s in rows], "page": page, "page_size": page_size})

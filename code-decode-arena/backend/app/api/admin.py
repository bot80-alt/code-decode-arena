from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import require_admin
from app.core.database import get_db
from app.core.response import ok
from app.models import Contest, LeaderboardEntry, Question, Submission, TestCase, User
from app.schemas import QuestionAdminUpdate, TestCaseAdminIn
from app.services.audit import write_audit
from app.services.questions import question_to_public

router = APIRouter(prefix="/admin", tags=["admin"])


class ContestUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    is_active: bool | None = None
    duration_minutes: int | None = None
    starts_at: str | None = None
    ends_at: str | None = None


@router.get("/users")
def list_users(page: int = 1, page_size: int = 20, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.scalars(select(User).order_by(User.id).offset((page - 1) * page_size).limit(page_size)).all()
    return ok(
        {
            "items": [{"id": u.id, "email": u.email, "name": u.name, "role": u.role.value, "is_active": u.is_active} for u in rows],
            "page": page,
            "page_size": page_size,
        }
    )


@router.get("/questions")
def admin_questions(page: int = 1, page_size: int = 50, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.scalars(
        select(Question).options(selectinload(Question.test_cases)).order_by(Question.id).offset((page - 1) * page_size).limit(page_size)
    ).all()
    items = []
    for q in rows:
        pub = question_to_public(q).model_dump()
        pub["reference_solution"] = q.reference_solution
        pub["reference_algorithm"] = q.reference_algorithm
        pub["test_cases"] = [
            {
                "id": tc.id,
                "name": tc.name,
                "input_data": tc.input_data,
                "expected_output": tc.expected_output,
                "is_hidden": tc.is_hidden,
                "is_sample": tc.is_sample,
                "order_index": tc.order_index,
            }
            for tc in q.test_cases
        ]
        items.append(pub)
    return ok({"items": items, "page": page, "page_size": page_size})


@router.patch("/questions/{question_id}")
def update_question(
    question_id: int,
    body: QuestionAdminUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    q = db.get(Question, question_id)
    if not q:
        return {"success": False, "data": None, "error": {"code": "NOT_FOUND", "message": "Question not found"}}
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(q, field, value)
    write_audit(db, action="admin.question.update", user_id=admin.id, resource_type="question", resource_id=str(q.id))
    db.commit()
    return ok({"id": q.id})


@router.post("/questions/{question_id}/test-cases")
def add_test_case(
    question_id: int,
    body: TestCaseAdminIn,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    q = db.get(Question, question_id)
    if not q:
        return {"success": False, "data": None, "error": {"code": "NOT_FOUND", "message": "Question not found"}}
    tc = TestCase(question_id=q.id, **body.model_dump())
    db.add(tc)
    write_audit(db, action="admin.testcase.create", user_id=admin.id, resource_type="question", resource_id=str(q.id))
    db.commit()
    db.refresh(tc)
    return ok({"id": tc.id})


@router.delete("/test-cases/{test_case_id}")
def delete_test_case(test_case_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    tc = db.get(TestCase, test_case_id)
    if not tc:
        return {"success": False, "data": None, "error": {"code": "NOT_FOUND", "message": "Not found"}}
    db.delete(tc)
    write_audit(db, action="admin.testcase.delete", user_id=admin.id, resource_type="testcase", resource_id=str(test_case_id))
    db.commit()
    return ok({"deleted": True})


@router.get("/submissions")
def admin_submissions(page: int = 1, page_size: int = 20, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.scalars(select(Submission).order_by(Submission.created_at.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return ok(
        {
            "items": [
                {
                    "id": s.id,
                    "user_id": s.user_id,
                    "question_id": s.question_id,
                    "language": s.language.value,
                    "status": s.status.value,
                    "is_official": s.is_official,
                    "score_awarded": s.score_awarded,
                    "created_at": s.created_at.isoformat(),
                }
                for s in rows
            ],
            "page": page,
            "page_size": page_size,
        }
    )


@router.get("/contests")
def list_contests(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.scalars(select(Contest).order_by(Contest.id.desc())).all()
    return ok(
        [
            {
                "id": c.id,
                "title": c.title,
                "description": c.description,
                "is_active": c.is_active,
                "starts_at": c.starts_at.isoformat() if c.starts_at else None,
                "ends_at": c.ends_at.isoformat() if c.ends_at else None,
                "duration_minutes": c.duration_minutes,
            }
            for c in rows
        ]
    )


@router.patch("/contests/{contest_id}")
def update_contest(contest_id: int, body: ContestUpdate, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    from datetime import datetime

    c = db.get(Contest, contest_id)
    if not c:
        return {"success": False, "data": None, "error": {"code": "NOT_FOUND", "message": "Contest not found"}}
    data = body.model_dump(exclude_unset=True)
    for k, v in data.items():
        if k in ("starts_at", "ends_at") and v:
            setattr(c, k, datetime.fromisoformat(v.replace("Z", "+00:00")))
        elif k in ("starts_at", "ends_at") and v is None:
            setattr(c, k, None)
        else:
            setattr(c, k, v)
    write_audit(db, action="admin.contest.update", user_id=admin.id, resource_type="contest", resource_id=str(c.id))
    db.commit()
    return ok({"id": c.id})


@router.get("/leaderboard")
def admin_leaderboard(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.scalars(select(LeaderboardEntry).order_by(LeaderboardEntry.rank.asc())).all()
    return ok(
        [
            {
                "rank": r.rank,
                "user_id": r.user_id,
                "total_score": r.total_score,
                "solved_count": r.solved_count,
                "accuracy": r.accuracy,
            }
            for r in rows
        ]
    )

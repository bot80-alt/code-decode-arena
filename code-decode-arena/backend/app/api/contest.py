from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.response import ok
from app.models import LeaderboardEntry, Question, Round, User
from app.schemas import ContestOut, DashboardOut, RoundOut, UserOut
from app.services.scoring import contest_remaining_seconds, get_active_contest

router = APIRouter(tags=["contest"])


@router.get("/dashboard")
def dashboard(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    contest = get_active_contest(db)
    entry = None
    if contest:
        entry = db.scalar(
            select(LeaderboardEntry).where(
                LeaderboardEntry.contest_id == contest.id, LeaderboardEntry.user_id == user.id
            )
        )
    remaining = contest_remaining_seconds(contest)
    contest_out = None
    if contest:
        contest_out = ContestOut(
            id=contest.id,
            title=contest.title,
            description=contest.description,
            starts_at=contest.starts_at,
            ends_at=contest.ends_at,
            duration_minutes=contest.duration_minutes,
            is_active=contest.is_active,
            remaining_seconds=remaining,
        )
    return ok(
        DashboardOut(
            user=UserOut.model_validate(user),
            contest=contest_out,
            total_score=entry.total_score if entry else 0,
            rank=entry.rank if entry else None,
            accuracy=entry.accuracy if entry else 0.0,
            solved_count=entry.solved_count if entry else 0,
            remaining_seconds=remaining,
        ).model_dump()
    )


@router.get("/rounds")
def list_rounds(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    contest = get_active_contest(db)
    if not contest:
        return ok([])
    rounds = db.scalars(
        select(Round).where(Round.contest_id == contest.id).order_by(Round.number)
    ).all()
    out = []
    for r in rounds:
        count = len(db.scalars(select(Question).where(Question.round_id == r.id)).all())
        out.append(
            RoundOut(
                id=r.id,
                number=r.number,
                title=r.title,
                description=r.description,
                max_attempts_note=r.max_attempts_note,
                question_count=count,
            ).model_dump()
        )
    return ok(out)


@router.get("/questions")
def list_questions(
    round_id: int | None = None,
    page: int = 1,
    page_size: int = 50,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = select(Question).order_by(Question.round_id, Question.number)
    if round_id:
        q = q.where(Question.round_id == round_id)
    rows = db.scalars(q.offset((page - 1) * page_size).limit(page_size)).all()
    data = [
        {
            "id": r.id,
            "round_id": r.round_id,
            "number": r.number,
            "title": r.title,
            "difficulty": r.difficulty.value,
            "difficulty_label": r.difficulty_label,
            "points": r.points,
        }
        for r in rows
    ]
    return ok({"items": data, "page": page, "page_size": page_size})


@router.get("/questions/{question_id}")
def get_question(question_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.scalar(
        select(Question).options(selectinload(Question.test_cases)).where(Question.id == question_id)
    )
    if not q:
        return {"success": False, "data": None, "error": {"code": "NOT_FOUND", "message": "Question not found"}}
    from app.services.questions import question_to_public

    return ok(question_to_public(q).model_dump())


@router.get("/leaderboard")
def leaderboard(
    page: int = 1,
    page_size: int = 20,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    contest = get_active_contest(db)
    if not contest:
        return ok({"items": [], "page": page, "page_size": page_size})
    rows = db.scalars(
        select(LeaderboardEntry)
        .where(LeaderboardEntry.contest_id == contest.id)
        .order_by(LeaderboardEntry.total_score.desc(), LeaderboardEntry.solved_count.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    items = []
    for row in rows:
        u = db.get(User, row.user_id)
        items.append(
            {
                "rank": row.rank,
                "user_id": row.user_id,
                "name": u.name if u else "",
                "total_score": row.total_score,
                "solved_count": row.solved_count,
                "accuracy": row.accuracy,
            }
        )
    return ok({"items": items, "page": page, "page_size": page_size})

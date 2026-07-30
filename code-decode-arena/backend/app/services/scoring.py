from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Contest, LeaderboardEntry, Score, Submission, SubmissionStatus


def get_active_contest(db: Session) -> Contest | None:
    return db.scalar(select(Contest).where(Contest.is_active.is_(True)).order_by(Contest.id.desc()))


def contest_remaining_seconds(contest: Contest | None) -> int | None:
    if not contest or not contest.ends_at:
        return None
    ends = contest.ends_at
    if ends.tzinfo is None:
        ends = ends.replace(tzinfo=timezone.utc)
    delta = (ends - datetime.now(timezone.utc)).total_seconds()
    return max(0, int(delta))


def contest_is_open(contest: Contest | None) -> bool:
    if not contest or not contest.is_active:
        return False
    now = datetime.now(timezone.utc)
    if contest.starts_at:
        starts = contest.starts_at if contest.starts_at.tzinfo else contest.starts_at.replace(tzinfo=timezone.utc)
        if now < starts:
            return False
    if contest.ends_at:
        ends = contest.ends_at if contest.ends_at.tzinfo else contest.ends_at.replace(tzinfo=timezone.utc)
        if now > ends:
            return False
    return True


def update_score_and_leaderboard(
    db: Session,
    *,
    user_id: int,
    question_id: int,
    contest_id: int,
    status: SubmissionStatus,
    points: int,
    is_official: bool,
) -> None:
    if not is_official:
        return

    score = db.scalar(
        select(Score).where(Score.user_id == user_id, Score.question_id == question_id)
    )
    if not score:
        score = Score(user_id=user_id, question_id=question_id)
        db.add(score)
        db.flush()

    score.attempts += 1
    score.last_status = status.value
    if status == SubmissionStatus.ACCEPTED and not score.solved:
        score.solved = True
        score.best_score = points
    elif status == SubmissionStatus.ACCEPTED:
        score.best_score = max(score.best_score, points)

    # Accuracy: accepted official / total official submissions for user
    total = db.scalar(
        select(func.count()).select_from(Submission).where(
            Submission.user_id == user_id, Submission.is_official.is_(True)
        )
    ) or 0
    accepted = db.scalar(
        select(func.count()).select_from(Submission).where(
            Submission.user_id == user_id,
            Submission.is_official.is_(True),
            Submission.status == SubmissionStatus.ACCEPTED,
        )
    ) or 0
    accuracy = (accepted / total) if total else 0.0

    total_score = db.scalar(
        select(func.coalesce(func.sum(Score.best_score), 0)).where(Score.user_id == user_id)
    ) or 0
    solved_count = db.scalar(
        select(func.count()).select_from(Score).where(Score.user_id == user_id, Score.solved.is_(True))
    ) or 0

    entry = db.scalar(
        select(LeaderboardEntry).where(
            LeaderboardEntry.contest_id == contest_id, LeaderboardEntry.user_id == user_id
        )
    )
    if not entry:
        entry = LeaderboardEntry(contest_id=contest_id, user_id=user_id)
        db.add(entry)
    entry.total_score = int(total_score)
    entry.solved_count = int(solved_count)
    entry.accuracy = float(accuracy)

    # Recompute ranks for contest
    rows = db.scalars(
        select(LeaderboardEntry)
        .where(LeaderboardEntry.contest_id == contest_id)
        .order_by(LeaderboardEntry.total_score.desc(), LeaderboardEntry.solved_count.desc(), LeaderboardEntry.id.asc())
    ).all()
    for i, row in enumerate(rows, start=1):
        row.rank = i

    db.commit()

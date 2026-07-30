"""Auth and API integration tests using SQLite."""

from __future__ import annotations

import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Force env before app import
os.environ["DATABASE_URL"] = "sqlite+pysqlite:///:memory:"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-for-unit-tests-32b"
os.environ["COOKIE_SECURE"] = "false"
os.environ["RATE_LIMIT_ENABLED"] = "false"

from app.core.database import Base, get_db
from app.main import app
from app.models import Contest, Difficulty, Question, Round, TestCase, User, UserRole
from app.core.security import hash_password
from datetime import datetime, timedelta, timezone


engine = create_engine(
    "sqlite+pysqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(bind=engine)


@pytest.fixture()
def db():
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db):
    def override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db

    # seed contest + question
    now = datetime.now(timezone.utc)
    contest = Contest(
        title="Test Contest",
        description="t",
        starts_at=now - timedelta(hours=1),
        ends_at=now + timedelta(hours=2),
        is_active=True,
    )
    db.add(contest)
    db.flush()
    rnd = Round(contest_id=contest.id, number=1, title="R1")
    db.add(rnd)
    db.flush()
    q = Question(
        round_id=rnd.id,
        number=1,
        title="Double",
        difficulty=Difficulty.EASY,
        difficulty_label="Easy",
        problem_statement="Read n, print 2n",
        points=100,
    )
    db.add(q)
    db.flush()
    db.add(
        TestCase(
            question_id=q.id,
            name="sample",
            input_data="2\n",
            expected_output="4\n",
            is_hidden=False,
            is_sample=True,
        )
    )
    db.add(
        TestCase(
            question_id=q.id,
            name="hidden",
            input_data="5\n",
            expected_output="10\n",
            is_hidden=True,
            is_sample=False,
        )
    )
    admin = User(
        email="admin@test.com",
        name="Admin",
        password_hash=hash_password("AdminPass123!"),
        role=UserRole.ADMIN,
    )
    db.add(admin)
    db.commit()

    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def test_register_login_me_refresh_logout(client):
    r = client.post("/api/auth/register", json={"email": "a@b.com", "name": "A", "password": "password1"})
    assert r.status_code == 200
    assert r.json()["success"] is True
    token = r.json()["data"]["access_token"]

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.json()["data"]["email"] == "a@b.com"

    # refresh via cookie set by register
    ref = client.post("/api/auth/refresh")
    assert ref.json()["success"] is True
    new_token = ref.json()["data"]["access_token"]
    assert new_token

    # second refresh uses rotated cookie
    ref2 = client.post("/api/auth/refresh")
    assert ref2.json()["success"] is True

    out = client.post("/api/auth/logout")
    assert out.json()["success"] is True


def test_admin_required(client):
    r = client.post("/api/auth/register", json={"email": "p@b.com", "name": "P", "password": "password1"})
    token = r.json()["data"]["access_token"]
    denied = client.get("/api/admin/users", headers={"Authorization": f"Bearer {token}"})
    assert denied.status_code == 403


def test_question_privacy_no_hidden_tests(client):
    r = client.post("/api/auth/login", json={"email": "admin@test.com", "password": "AdminPass123!"})
    assert r.json().get("success"), r.json()
    token = r.json()["data"]["access_token"]
    qs = client.get("/api/questions", headers={"Authorization": f"Bearer {token}"})
    qid = qs.json()["data"]["items"][0]["id"]
    detail = client.get(f"/api/questions/{qid}", headers={"Authorization": f"Bearer {token}"})
    body = detail.json()["data"]
    assert "reference_solution" not in body
    assert "is_hidden" not in str(body.get("visible_test_cases"))
    assert len(body["visible_test_cases"]) == 1
    assert set(body["visible_test_cases"][0].keys()) <= {
        "id",
        "name",
        "input_data",
        "expected_output",
        "order_index",
    }


def test_submit_and_score(client):
    r = client.post("/api/auth/register", json={"email": "s@b.com", "name": "S", "password": "password1"})
    token = r.json()["data"]["access_token"]
    qs = client.get("/api/questions", headers={"Authorization": f"Bearer {token}"})
    qid = qs.json()["data"]["items"][0]["id"]
    sub = client.post(
        "/api/submissions/submit",
        headers={"Authorization": f"Bearer {token}"},
        json={"question_id": qid, "language": "python", "source_code": "print(int(input())*2)\n"},
    )
    assert sub.json()["success"] is True
    assert sub.json()["data"]["status"] == "ACCEPTED"
    dash = client.get("/api/dashboard", headers={"Authorization": f"Bearer {token}"})
    assert dash.json()["data"]["total_score"] == 100


def test_contest_closed_rejects(client, db):
    contest = db.query(Contest).first()
    contest.ends_at = datetime.now(timezone.utc) - timedelta(minutes=1)
    db.commit()
    r = client.post("/api/auth/register", json={"email": "z@b.com", "name": "Z", "password": "password1"})
    token = r.json()["data"]["access_token"]
    qs = client.get("/api/questions", headers={"Authorization": f"Bearer {token}"})
    qid = qs.json()["data"]["items"][0]["id"]
    sub = client.post(
        "/api/submissions/submit",
        headers={"Authorization": f"Bearer {token}"},
        json={"question_id": qid, "language": "python", "source_code": "print(1)\n"},
    )
    assert sub.json()["success"] is False
    assert sub.json()["error"]["code"] == "CONTEST_CLOSED"

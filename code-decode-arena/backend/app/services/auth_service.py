from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token_pair,
    hash_password,
    hash_token,
    verify_password,
)
from app.models import RefreshToken, User, UserRole
from app.services.audit import write_audit


REFRESH_COOKIE = "cda_refresh"


def register_user(db: Session, *, email: str, name: str, password: str, ip: str | None) -> User:
    existing = db.scalar(select(User).where(User.email == email.lower()))
    if existing:
        raise ValueError("EMAIL_TAKEN")
    user = User(
        email=email.lower(),
        name=name,
        password_hash=hash_password(password),
        role=UserRole.PARTICIPANT,
    )
    db.add(user)
    db.flush()
    write_audit(db, action="auth.register", user_id=user.id, ip_address=ip)
    db.commit()
    db.refresh(user)
    return user


def authenticate(db: Session, *, email: str, password: str) -> User | None:
    user = db.scalar(select(User).where(User.email == email.lower()))
    if not user or not user.is_active:
        return None
    if not verify_password(user.password_hash, password):
        return None
    return user


def issue_tokens(db: Session, user: User) -> tuple[str, str]:
    access = create_access_token(user_id=user.id, role=user.role.value)
    raw, jti, expires = create_refresh_token_pair()
    db.add(
        RefreshToken(
            user_id=user.id,
            jti=jti,
            token_hash=hash_token(raw),
            expires_at=expires,
        )
    )
    db.commit()
    return access, raw


def rotate_refresh(db: Session, raw_refresh: str) -> tuple[User, str, str] | None:
    """Rotate refresh token. Returns (user, access, new_raw_refresh) or None."""
    th = hash_token(raw_refresh)
    token = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == th))
    if not token or token.revoked:
        return None
    if token.expires_at.replace(tzinfo=timezone.utc) < datetime.now(timezone.utc):
        token.revoked = True
        db.commit()
        return None

    user = db.get(User, token.user_id)
    if not user or not user.is_active:
        return None

    # Revoke old, issue new
    raw_new, jti_new, expires_new = create_refresh_token_pair()
    token.revoked = True
    token.replaced_by = jti_new
    db.add(
        RefreshToken(
            user_id=user.id,
            jti=jti_new,
            token_hash=hash_token(raw_new),
            expires_at=expires_new,
        )
    )
    db.commit()
    access = create_access_token(user_id=user.id, role=user.role.value)
    return user, access, raw_new


def revoke_refresh(db: Session, raw_refresh: str | None) -> None:
    if not raw_refresh:
        return
    th = hash_token(raw_refresh)
    token = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == th))
    if token and not token.revoked:
        token.revoked = True
        db.commit()


def ensure_admin(db: Session) -> User:
    user = db.scalar(select(User).where(User.email == settings.admin_email.lower()))
    if user:
        if user.role != UserRole.ADMIN:
            user.role = UserRole.ADMIN
            db.commit()
        return user
    user = User(
        email=settings.admin_email.lower(),
        name=settings.admin_name,
        password_hash=hash_password(settings.admin_password),
        role=UserRole.ADMIN,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

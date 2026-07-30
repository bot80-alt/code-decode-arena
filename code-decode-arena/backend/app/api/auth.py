from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.api.deps import client_ip, get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.core.limiter import limit
from app.core.response import ok
from app.models import User
from app.schemas import LoginRequest, RegisterRequest, TokenData, UserOut
from app.services import auth_service
from app.services.audit import write_audit
from app.services.auth_service import REFRESH_COOKIE

router = APIRouter(prefix="/auth", tags=["auth"])


def _set_refresh_cookie(response: Response, raw: str) -> None:
    response.set_cookie(
        key=REFRESH_COOKIE,
        value=raw,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        domain=settings.cookie_domain or None,
        max_age=settings.refresh_token_expire_days * 24 * 3600,
        path="/api/auth",
    )


def _clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(key=REFRESH_COOKIE, path="/api/auth", domain=settings.cookie_domain or None)


@router.post("/register")
@limit(settings.rate_limit_auth)
def register(body: RegisterRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    try:
        user = auth_service.register_user(
            db, email=body.email, name=body.name, password=body.password, ip=client_ip(request)
        )
    except ValueError:
        return {"success": False, "data": None, "error": {"code": "EMAIL_TAKEN", "message": "Email already registered"}}
    access, refresh = auth_service.issue_tokens(db, user)
    _set_refresh_cookie(response, refresh)
    data = TokenData(access_token=access, user=UserOut.model_validate(user))
    return ok(data.model_dump())


@router.post("/login")
@limit(settings.rate_limit_auth)
def login(body: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    user = auth_service.authenticate(db, email=body.email, password=body.password)
    if not user:
        write_audit(db, action="auth.login_failed", detail=body.email, ip_address=client_ip(request))
        db.commit()
        return {"success": False, "data": None, "error": {"code": "INVALID_CREDENTIALS", "message": "Invalid email or password"}}
    access, refresh = auth_service.issue_tokens(db, user)
    write_audit(db, action="auth.login", user_id=user.id, ip_address=client_ip(request))
    db.commit()
    _set_refresh_cookie(response, refresh)
    return ok(TokenData(access_token=access, user=UserOut.model_validate(user)).model_dump())


@router.post("/refresh")
@limit(settings.rate_limit_auth)
def refresh(request: Request, response: Response, db: Session = Depends(get_db)):
    raw = request.cookies.get(REFRESH_COOKIE)
    if not raw:
        return {"success": False, "data": None, "error": {"code": "NO_REFRESH", "message": "Missing refresh token"}}
    rotated = auth_service.rotate_refresh(db, raw)
    if not rotated:
        _clear_refresh_cookie(response)
        return {"success": False, "data": None, "error": {"code": "INVALID_REFRESH", "message": "Refresh token invalid or expired"}}
    user, access, new_raw = rotated
    _set_refresh_cookie(response, new_raw)
    write_audit(db, action="auth.refresh", user_id=user.id, ip_address=client_ip(request))
    db.commit()
    return ok(TokenData(access_token=access, user=UserOut.model_validate(user)).model_dump())


@router.post("/logout")
@limit(settings.rate_limit_auth)
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    raw = request.cookies.get(REFRESH_COOKIE)
    auth_service.revoke_refresh(db, raw)
    user_id = None
    # best-effort audit without requiring access token
    _clear_refresh_cookie(response)
    write_audit(db, action="auth.logout", user_id=user_id, ip_address=client_ip(request))
    db.commit()
    return ok({"logged_out": True})


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return ok(UserOut.model_validate(user).model_dump())

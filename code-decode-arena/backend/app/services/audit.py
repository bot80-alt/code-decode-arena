from sqlalchemy.orm import Session

from app.models import AuditLog


def write_audit(
    db: Session,
    *,
    action: str,
    user_id: int | None = None,
    resource_type: str = "",
    resource_id: str = "",
    detail: str = "",
    ip_address: str | None = None,
) -> None:
    # Never log secrets — callers must sanitize detail
    db.add(
        AuditLog(
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            detail=detail[:4000],
            ip_address=ip_address,
        )
    )

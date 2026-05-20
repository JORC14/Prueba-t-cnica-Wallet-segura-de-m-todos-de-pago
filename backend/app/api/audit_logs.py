from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database import get_db
from app.models.audit_log import AuditLog
from app.models.user import User
from app.schemas import AuditLogListOut, AuditLogOut

router = APIRouter(prefix="/audit-logs", tags=["audit-logs"])


@router.get("/me", response_model=AuditLogListOut)
def list_my_audit_logs(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AuditLogListOut:
    filters = [AuditLog.user_id == current_user.id]
    total = db.scalar(select(func.count()).select_from(AuditLog).where(*filters)) or 0
    rows = db.scalars(
        select(AuditLog)
        .where(*filters)
        .order_by(AuditLog.created_at.desc())
        .offset(skip)
        .limit(limit)
    ).all()
    return AuditLogListOut(
        items=[AuditLogOut.model_validate(row) for row in rows],
        total=total,
        skip=skip,
        limit=limit,
    )

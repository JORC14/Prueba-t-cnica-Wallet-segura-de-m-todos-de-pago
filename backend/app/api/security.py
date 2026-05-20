from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database import get_db
from app.models.audit_log import AuditLog
from app.models.payment_method import PaymentMethod, PaymentMethodStatus
from app.models.user import User
from app.schemas import SecuritySummaryOut

router = APIRouter(prefix="/security", tags=["security"])


@router.get("/me", response_model=SecuritySummaryOut)
def get_security_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SecuritySummaryOut:
    active_methods = db.scalar(
        select(func.count())
        .select_from(PaymentMethod)
        .where(
            PaymentMethod.user_id == current_user.id,
            PaymentMethod.status == PaymentMethodStatus.active,
        )
    ) or 0
    inactive_methods = db.scalar(
        select(func.count())
        .select_from(PaymentMethod)
        .where(
            PaymentMethod.user_id == current_user.id,
            PaymentMethod.status == PaymentMethodStatus.inactive,
        )
    ) or 0
    duplicate_attempts_blocked = db.scalar(
        select(func.count())
        .select_from(AuditLog)
        .where(
            AuditLog.user_id == current_user.id,
            AuditLog.action == "payment_method_duplicate_blocked",
        )
    ) or 0
    last_login = db.scalar(
        select(AuditLog.created_at)
        .where(
            AuditLog.user_id == current_user.id,
            AuditLog.action == "login_success",
        )
        .order_by(AuditLog.created_at.desc())
        .limit(1)
    )
    return SecuritySummaryOut(
        active_methods=active_methods,
        inactive_methods=inactive_methods,
        duplicate_attempts_blocked=duplicate_attempts_blocked,
        last_login_at=last_login,
    )

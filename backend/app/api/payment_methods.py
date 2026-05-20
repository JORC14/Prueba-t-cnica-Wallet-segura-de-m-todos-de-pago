from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.security import encrypt_value, fingerprint_identifier, mask_identifier, normalize_identifier
from app.database import get_db
from app.models.payment_method import PaymentMethod, PaymentMethodStatus, PaymentMethodType
from app.models.user import User
from app.schemas import CardDetectionOut, CardDetectionRequest, MessageOut, PaymentMethodCreate, PaymentMethodListOut, PaymentMethodOut
from app.services.audit import write_audit_log
from app.services.card_detection import detect_card_metadata

router = APIRouter(prefix="/payment-methods", tags=["payment-methods"])


def to_payment_method_out(payment_method: PaymentMethod) -> PaymentMethodOut:
    masked_identifier = f"**** **** **** {payment_method.identifier_last4}"
    return PaymentMethodOut(
        id=payment_method.id,
        method_type=payment_method.method_type,
        alias=payment_method.alias,
        institution=payment_method.institution,
        currency=payment_method.currency,
        masked_identifier=masked_identifier,
        card_brand=payment_method.card_brand,
        issuer_country=payment_method.issuer_country,
        detected_institution=payment_method.detected_institution,
        status=payment_method.status,
        created_at=payment_method.created_at,
        updated_at=payment_method.updated_at,
        deactivated_at=payment_method.deactivated_at,
    )


@router.get("", response_model=PaymentMethodListOut)
def list_payment_methods(
    request: Request,
    status_filter: PaymentMethodStatus | None = Query(default=None, alias="status"),
    method_type: PaymentMethodType | None = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PaymentMethodListOut:
    filters = [PaymentMethod.user_id == current_user.id]
    if status_filter:
        filters.append(PaymentMethod.status == status_filter)
    if method_type:
        filters.append(PaymentMethod.method_type == method_type)

    total = db.scalar(select(func.count()).select_from(PaymentMethod).where(*filters)) or 0
    rows = db.scalars(
        select(PaymentMethod)
        .where(*filters)
        .order_by(PaymentMethod.created_at.desc())
        .offset(skip)
        .limit(limit)
    ).all()

    write_audit_log(
        db,
        request=request,
        action="payment_methods_listed",
        entity="payment_method",
        user_id=current_user.id,
        metadata={"total": total},
    )
    return PaymentMethodListOut(items=[to_payment_method_out(row) for row in rows], total=total, skip=skip, limit=limit)


@router.post("", response_model=PaymentMethodOut, status_code=status.HTTP_201_CREATED)
def create_payment_method(
    payload: PaymentMethodCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PaymentMethodOut:
    normalized_identifier = normalize_identifier(payload.identifier)
    fingerprint = fingerprint_identifier(payload.identifier)
    duplicate = db.scalar(
        select(PaymentMethod).where(
            PaymentMethod.user_id == current_user.id,
            PaymentMethod.method_type == payload.method_type,
            PaymentMethod.identifier_fingerprint == fingerprint,
        )
    )
    if duplicate:
        write_audit_log(
            db,
            request=request,
            action="payment_method_duplicate_blocked",
            entity="payment_method",
            user_id=current_user.id,
            entity_id=str(duplicate.id),
            metadata={"method_type": payload.method_type.value},
        )
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Payment method already registered")

    card_detection = detect_card_metadata(normalized_identifier) if payload.method_type == PaymentMethodType.card else None
    _, last4 = mask_identifier(normalized_identifier)
    payment_method = PaymentMethod(
        user_id=current_user.id,
        method_type=payload.method_type,
        alias=payload.alias,
        institution=payload.institution,
        currency=payload.currency,
        identifier_encrypted=encrypt_value(normalized_identifier),
        identifier_fingerprint=fingerprint,
        identifier_last4=last4,
        card_brand=card_detection.card_brand if card_detection else None,
        issuer_country=card_detection.issuer_country if card_detection else None,
        detected_institution=card_detection.detected_institution if card_detection else None,
        status=PaymentMethodStatus.active,
    )
    db.add(payment_method)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Payment method already registered") from None
    db.refresh(payment_method)

    write_audit_log(
        db,
        request=request,
        action="payment_method_created",
        entity="payment_method",
        user_id=current_user.id,
        entity_id=str(payment_method.id),
        metadata={
            "method_type": payload.method_type.value,
            "card_brand": card_detection.card_brand if card_detection else None,
            "issuer_country": card_detection.issuer_country if card_detection else None,
        },
    )
    return to_payment_method_out(payment_method)


@router.post("/detect-card", response_model=CardDetectionOut)
def detect_card(
    payload: CardDetectionRequest,
    current_user: User = Depends(get_current_user),
) -> CardDetectionOut:
    del current_user
    detection = detect_card_metadata(payload.identifier)
    return CardDetectionOut(
        card_brand=detection.card_brand,
        issuer_country=detection.issuer_country,
        detected_institution=detection.detected_institution,
        matched_bin=detection.matched_bin,
    )


@router.get("/{payment_method_id}", response_model=PaymentMethodOut)
def get_payment_method(
    payment_method_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PaymentMethodOut:
    payment_method = db.scalar(
        select(PaymentMethod).where(
            PaymentMethod.id == payment_method_id,
            PaymentMethod.user_id == current_user.id,
        )
    )
    if not payment_method:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment method not found")

    write_audit_log(
        db,
        request=request,
        action="payment_method_viewed",
        entity="payment_method",
        user_id=current_user.id,
        entity_id=str(payment_method.id),
    )
    return to_payment_method_out(payment_method)


@router.delete("/{payment_method_id}", response_model=MessageOut)
def deactivate_payment_method(
    payment_method_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MessageOut:
    payment_method = db.scalar(
        select(PaymentMethod).where(
            PaymentMethod.id == payment_method_id,
            PaymentMethod.user_id == current_user.id,
        )
    )
    if not payment_method:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment method not found")
    if payment_method.status == PaymentMethodStatus.inactive:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Payment method already inactive")

    payment_method.status = PaymentMethodStatus.inactive
    payment_method.deactivated_at = datetime.now(timezone.utc)
    db.commit()

    write_audit_log(
        db,
        request=request,
        action="payment_method_deactivated",
        entity="payment_method",
        user_id=current_user.id,
        entity_id=str(payment_method.id),
    )
    return MessageOut(message="Payment method deactivated")

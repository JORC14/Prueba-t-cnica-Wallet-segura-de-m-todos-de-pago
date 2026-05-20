from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.security import create_access_token, hash_password, verify_password
from app.database import get_db
from app.models.user import User
from app.schemas import MessageOut, TokenOut, UserCreate, UserLogin, UserOut
from app.services.audit import write_audit_log

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
def register(payload: UserCreate, request: Request, db: Session = Depends(get_db)) -> TokenOut:
    existing = db.scalar(select(User).where(User.email == payload.email.lower()))
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")

    user = User(
        email=payload.email.lower(),
        full_name=payload.full_name,
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered") from None
    db.refresh(user)

    write_audit_log(db, request=request, action="user_registered", entity="user", user_id=user.id, entity_id=str(user.id))
    token = create_access_token(str(user.id))
    return TokenOut(access_token=token, user=UserOut.model_validate(user))


@router.post("/login", response_model=TokenOut)
def login(payload: UserLogin, request: Request, db: Session = Depends(get_db)) -> TokenOut:
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    if not user:
        write_audit_log(
            db,
            request=request,
            action="login_failed",
            entity="user",
            metadata={"reason": "user_not_found", "email": payload.email.lower()},
        )
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Usuario incorrecto")

    if not verify_password(payload.password, user.password_hash):
        write_audit_log(
            db,
            request=request,
            action="login_failed",
            entity="user",
            user_id=user.id,
            entity_id=str(user.id),
            metadata={"reason": "invalid_password"},
        )
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Contrasena incorrecta")

    write_audit_log(db, request=request, action="login_success", entity="user", user_id=user.id, entity_id=str(user.id))
    token = create_access_token(str(user.id))
    return TokenOut(access_token=token, user=UserOut.model_validate(user))


@router.post("/logout", response_model=MessageOut)
def logout(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MessageOut:
    write_audit_log(
        db,
        request=request,
        action="logout",
        entity="user",
        user_id=current_user.id,
        entity_id=str(current_user.id),
    )
    return MessageOut(message="Session closed")

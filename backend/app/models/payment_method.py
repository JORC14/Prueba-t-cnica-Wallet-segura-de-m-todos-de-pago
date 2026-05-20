import enum
from datetime import datetime, timezone

from sqlalchemy import DateTime, Enum, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class PaymentMethodType(str, enum.Enum):
    card = "card"
    bank_account = "bank_account"
    clabe = "clabe"
    other = "other"


class PaymentMethodStatus(str, enum.Enum):
    active = "active"
    inactive = "inactive"


class PaymentMethod(Base):
    __tablename__ = "payment_methods"
    __table_args__ = (
        UniqueConstraint("user_id", "method_type", "identifier_fingerprint", name="uq_payment_method_fingerprint"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    method_type: Mapped[PaymentMethodType] = mapped_column(Enum(PaymentMethodType), nullable=False)
    alias: Mapped[str] = mapped_column(String(80), nullable=False)
    institution: Mapped[str] = mapped_column(String(120), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    identifier_encrypted: Mapped[str] = mapped_column(String(512), nullable=False)
    identifier_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False)
    identifier_last4: Mapped[str] = mapped_column(String(4), nullable=False)
    card_brand: Mapped[str | None] = mapped_column(String(40), nullable=True)
    issuer_country: Mapped[str | None] = mapped_column(String(2), nullable=True)
    detected_institution: Mapped[str | None] = mapped_column(String(120), nullable=True)
    status: Mapped[PaymentMethodStatus] = mapped_column(
        Enum(PaymentMethodStatus),
        default=PaymentMethodStatus.active,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
    )
    deactivated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user = relationship("User", back_populates="payment_methods")

from datetime import datetime
import re

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from app.models.payment_method import PaymentMethodStatus, PaymentMethodType


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("full_name")
    @classmethod
    def clean_full_name(cls, value: str) -> str:
        return " ".join(value.strip().split())


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    full_name: str
    created_at: datetime


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class MessageOut(BaseModel):
    message: str


class PaymentMethodCreate(BaseModel):
    method_type: PaymentMethodType
    alias: str = Field(min_length=2, max_length=80)
    institution: str = Field(min_length=2, max_length=120)
    currency: str = Field(min_length=3, max_length=3)
    identifier: str = Field(min_length=4, max_length=64)

    @field_validator("alias", "institution")
    @classmethod
    def clean_text(cls, value: str) -> str:
        return " ".join(value.strip().split())

    @field_validator("currency")
    @classmethod
    def clean_currency(cls, value: str) -> str:
        value = value.strip().upper()
        if not value.isalpha():
            raise ValueError("currency must be an ISO-like alphabetic code")
        return value

    @field_validator("identifier")
    @classmethod
    def clean_identifier(cls, value: str) -> str:
        value = value.strip()
        allowed = set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 -")
        if any(char not in allowed for char in value):
            raise ValueError("identifier contains invalid characters")
        return value

    @model_validator(mode="after")
    def validate_identifier_for_method_type(self) -> "PaymentMethodCreate":
        normalized = re.sub(r"[\s-]+", "", self.identifier).upper()
        if self.method_type == PaymentMethodType.card:
            if not normalized.isdigit() or not 13 <= len(normalized) <= 19 or not _is_luhn_valid(normalized):
                raise ValueError("card identifier must be a valid card-like number")
        elif self.method_type == PaymentMethodType.clabe:
            if not normalized.isdigit() or len(normalized) != 18:
                raise ValueError("CLABE identifier must contain exactly 18 digits")
        elif self.method_type == PaymentMethodType.bank_account:
            if not normalized.isalnum() or not 6 <= len(normalized) <= 20:
                raise ValueError("bank account identifier must contain 6 to 20 alphanumeric characters")
        return self


class PaymentMethodOut(BaseModel):
    id: int
    method_type: PaymentMethodType
    alias: str
    institution: str
    currency: str
    masked_identifier: str
    card_brand: str | None = None
    issuer_country: str | None = None
    detected_institution: str | None = None
    status: PaymentMethodStatus
    created_at: datetime
    updated_at: datetime
    deactivated_at: datetime | None = None


class PaymentMethodListOut(BaseModel):
    items: list[PaymentMethodOut]
    total: int
    skip: int
    limit: int


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    action: str
    entity: str
    entity_id: str | None
    created_at: datetime


class AuditLogListOut(BaseModel):
    items: list[AuditLogOut]
    total: int
    skip: int
    limit: int


class SecuritySummaryOut(BaseModel):
    active_methods: int
    inactive_methods: int
    duplicate_attempts_blocked: int
    last_login_at: datetime | None


class CardDetectionRequest(BaseModel):
    identifier: str = Field(min_length=6, max_length=64)

    @field_validator("identifier")
    @classmethod
    def clean_identifier(cls, value: str) -> str:
        value = value.strip()
        allowed = set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 -")
        if any(char not in allowed for char in value):
            raise ValueError("identifier contains invalid characters")
        return value


class CardDetectionOut(BaseModel):
    card_brand: str | None
    issuer_country: str | None
    detected_institution: str | None
    matched_bin: str | None


def _is_luhn_valid(value: str) -> bool:
    total = 0
    reverse_digits = value[::-1]
    for index, char in enumerate(reverse_digits):
        digit = int(char)
        if index % 2 == 1:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return total % 10 == 0

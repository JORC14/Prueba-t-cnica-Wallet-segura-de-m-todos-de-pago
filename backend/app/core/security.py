import hashlib
import hmac
import re
from datetime import datetime, timedelta, timezone
from typing import Any

from cryptography.fernet import Fernet
from jose import jwt
from passlib.context import CryptContext

from app.core.config import settings


pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
fernet = Fernet(settings.encryption_key.encode())


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    return pwd_context.verify(plain_password, password_hash)


def create_access_token(subject: str, expires_minutes: int | None = None) -> str:
    expires_delta = timedelta(minutes=expires_minutes or settings.access_token_expire_minutes)
    expire = datetime.now(timezone.utc) + expires_delta
    payload: dict[str, Any] = {"sub": subject, "exp": expire}
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def encrypt_value(value: str) -> str:
    return fernet.encrypt(value.encode()).decode()


def decrypt_value(encrypted_value: str) -> str:
    return fernet.decrypt(encrypted_value.encode()).decode()


def normalize_identifier(identifier: str) -> str:
    return re.sub(r"[\s-]+", "", identifier).upper()


def fingerprint_identifier(identifier: str) -> str:
    normalized = normalize_identifier(identifier)
    return hmac.new(
        settings.fingerprint_secret.encode(),
        normalized.encode(),
        hashlib.sha256,
    ).hexdigest()


def mask_identifier(identifier: str) -> tuple[str, str]:
    normalized = normalize_identifier(identifier)
    last4 = normalized[-4:] if len(normalized) >= 4 else normalized
    return f"**** **** **** {last4}", last4

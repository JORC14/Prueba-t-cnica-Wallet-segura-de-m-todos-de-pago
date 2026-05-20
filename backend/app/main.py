from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.api import audit_logs, auth, payment_methods, security, users
from app.core.config import settings
from app.database import Base, engine
from app.models import AuditLog, PaymentMethod, User  # noqa: F401


Base.metadata.create_all(bind=engine)


def ensure_sqlite_compatibility_columns() -> None:
    if not settings.database_url.startswith("sqlite"):
        return
    with engine.begin() as connection:
        columns = {
            row[1]
            for row in connection.execute(text("PRAGMA table_info(payment_methods)")).fetchall()
        }
        additions = {
            "card_brand": "ALTER TABLE payment_methods ADD COLUMN card_brand VARCHAR(40)",
            "issuer_country": "ALTER TABLE payment_methods ADD COLUMN issuer_country VARCHAR(2)",
            "detected_institution": "ALTER TABLE payment_methods ADD COLUMN detected_institution VARCHAR(120)",
        }
        for column, statement in additions.items():
            if column not in columns:
                connection.execute(text(statement))


ensure_sqlite_compatibility_columns()

app = FastAPI(
    title="Secure Payment Wallet API",
    version="1.0.0",
    description="API para administrar metodos de pago con manejo cuidadoso de informacion sensible.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api")
app.include_router(users.router, prefix="/api")
app.include_router(payment_methods.router, prefix="/api")
app.include_router(audit_logs.router, prefix="/api")
app.include_router(security.router, prefix="/api")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}

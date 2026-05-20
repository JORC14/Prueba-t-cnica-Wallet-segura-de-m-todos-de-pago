import os

os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["JWT_SECRET_KEY"] = "test-jwt-secret"
os.environ["FINGERPRINT_SECRET"] = "test-fingerprint-secret"
os.environ["ENCRYPTION_KEY"] = "MDEyMzQ1Njc4OWFiY2RlZjAxMjM0NTY3ODlhYmNkZWY="

from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models.audit_log import AuditLog  # noqa: E402
from app.models.payment_method import PaymentMethod  # noqa: E402


client = TestClient(app)


def setup_function():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def register_user(email: str = "ana@example.com") -> str:
    response = client.post(
        "/api/auth/register",
        json={
            "email": email,
            "full_name": "Ana Prueba",
            "password": "Secret123",
        },
    )
    assert response.status_code == 201
    return response.json()["access_token"]


def test_register_login_and_profile():
    token = register_user()

    profile = client.get("/api/users/me", headers={"Authorization": f"Bearer {token}"})
    assert profile.status_code == 200
    assert profile.json()["email"] == "ana@example.com"

    login = client.post("/api/auth/login", json={"email": "ana@example.com", "password": "Secret123"})
    assert login.status_code == 200
    assert login.json()["token_type"] == "bearer"


def test_login_returns_specific_errors_for_user_and_password():
    register_user()

    missing_user = client.post("/api/auth/login", json={"email": "missing@example.com", "password": "Secret123"})
    assert missing_user.status_code == 401
    assert missing_user.json()["detail"] == "Usuario incorrecto"

    wrong_password = client.post("/api/auth/login", json={"email": "ana@example.com", "password": "WrongPassword"})
    assert wrong_password.status_code == 401
    assert wrong_password.json()["detail"] == "Contrasena incorrecta"

    with SessionLocal() as db:
        failed_logins = db.query(AuditLog).filter(AuditLog.action == "login_failed").count()
        assert failed_logins == 2


def test_payment_method_flow_prevents_duplicates_and_masks_identifier():
    token = register_user()
    headers = {"Authorization": f"Bearer {token}"}
    payload = {
        "method_type": "card",
        "alias": "Nomina",
        "institution": "Banco Demo",
        "currency": "mxn",
        "identifier": "4111 1111 1111 1111",
    }

    created = client.post("/api/payment-methods", json=payload, headers=headers)
    assert created.status_code == 201
    body = created.json()
    assert body["currency"] == "MXN"
    assert body["masked_identifier"] == "**** **** **** 1111"
    assert "identifier" not in body

    duplicate = client.post("/api/payment-methods", json={**payload, "identifier": "4111111111111111"}, headers=headers)
    assert duplicate.status_code == 409

    security = client.get("/api/security/me", headers=headers)
    assert security.status_code == 200
    assert security.json()["active_methods"] == 1
    assert security.json()["duplicate_attempts_blocked"] == 1
    assert body["card_brand"] == "Visa"
    assert body["issuer_country"] == "US"
    assert body["detected_institution"] == "Visa Test Issuer"

    listed = client.get("/api/payment-methods?status=active", headers=headers)
    assert listed.status_code == 200
    assert listed.json()["total"] == 1

    detail = client.get(f"/api/payment-methods/{body['id']}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["status"] == "active"

    deleted = client.delete(f"/api/payment-methods/{body['id']}", headers=headers)
    assert deleted.status_code == 200

    detail_after_delete = client.get(f"/api/payment-methods/{body['id']}", headers=headers)
    assert detail_after_delete.status_code == 200
    assert detail_after_delete.json()["status"] == "inactive"

    audit_response = client.get("/api/audit-logs/me", headers=headers)
    assert audit_response.status_code == 200
    assert audit_response.json()["total"] >= 4
    assert any(item["action"] == "payment_method_deactivated" for item in audit_response.json()["items"])
    assert any(item["action"] == "payment_method_duplicate_blocked" for item in audit_response.json()["items"])

    with SessionLocal() as db:
        stored = db.get(PaymentMethod, body["id"])
        assert stored.identifier_encrypted != "4111111111111111"
        assert stored.identifier_fingerprint
        assert stored.identifier_last4 == "1111"
        assert db.query(AuditLog).filter(AuditLog.user_id.isnot(None)).count() >= 4


def test_user_cannot_access_another_users_payment_method():
    first_token = register_user("first@example.com")
    second_token = register_user("second@example.com")

    created = client.post(
        "/api/payment-methods",
        json={
            "method_type": "clabe",
            "alias": "Principal",
            "institution": "Banco Demo",
            "currency": "MXN",
            "identifier": "123456789012345678",
        },
        headers={"Authorization": f"Bearer {first_token}"},
    )
    assert created.status_code == 201

    leaked = client.get(
        f"/api/payment-methods/{created.json()['id']}",
        headers={"Authorization": f"Bearer {second_token}"},
    )
    assert leaked.status_code == 404


def test_payment_method_validates_identifier_by_type():
    token = register_user()
    headers = {"Authorization": f"Bearer {token}"}

    invalid_card = client.post(
        "/api/payment-methods",
        json={
            "method_type": "card",
            "alias": "Tarjeta mala",
            "institution": "Banco Demo",
            "currency": "MXN",
            "identifier": "4111111111111112",
        },
        headers=headers,
    )
    assert invalid_card.status_code == 422

    invalid_clabe = client.post(
        "/api/payment-methods",
        json={
            "method_type": "clabe",
            "alias": "CLABE mala",
            "institution": "Banco Demo",
            "currency": "MXN",
            "identifier": "12345",
        },
        headers=headers,
    )
    assert invalid_clabe.status_code == 422


def test_detect_card_metadata_endpoint():
    token = register_user()
    headers = {"Authorization": f"Bearer {token}"}

    detected_us = client.post(
        "/api/payment-methods/detect-card",
        json={"identifier": "4111 1111 1111 1111"},
        headers=headers,
    )
    assert detected_us.status_code == 200
    assert detected_us.json() == {
        "card_brand": "Visa",
        "issuer_country": "US",
        "detected_institution": "Visa Test Issuer",
        "matched_bin": "411111",
    }

    detected_mx = client.post(
        "/api/payment-methods/detect-card",
        json={"identifier": "4915 6600 0000 0007"},
        headers=headers,
    )
    assert detected_mx.status_code == 200
    assert detected_mx.json() == {
        "card_brand": "Visa",
        "issuer_country": "MX",
        "detected_institution": "Banorte",
        "matched_bin": "491566",
    }

from uuid import uuid4

import pytest
from sqlalchemy import select

from app.core.security import verify_password
from app.models.core import Organization, OrganizationMember, Role, User


def _registration_payload(**overrides):
    payload = {
        "email": f"registration-{uuid4().hex}@example.com",
        "password": "StrongPass123!",
        "full_name": "Test Admin",
        "organization_name": "Registration Test Organization",
    }
    payload.update(overrides)
    return payload


def test_registration_persists_account_and_allows_login(client, db_session_factory):
    payload = _registration_payload()

    response = client.post("/api/auth/register", json=payload)

    assert response.status_code == 201, response.text
    result = response.json()
    assert result["access_token"]
    assert result["token_type"] == "bearer"
    assert result["user"]["email"] == payload["email"]
    assert result["user"]["organization_name"] == payload["organization_name"]
    assert result["user"]["role"] == "BUSINESS_ADMIN"

    db = db_session_factory()
    try:
        user = db.scalar(select(User).where(User.email == payload["email"]))
        assert user is not None
        assert user.hashed_password != payload["password"]
        assert verify_password(payload["password"], user.hashed_password)

        organization = db.scalar(
            select(Organization).where(Organization.id == result["user"]["organization_id"])
        )
        assert organization is not None
        membership = db.scalar(
            select(OrganizationMember).where(
                OrganizationMember.organization_id == organization.id,
                OrganizationMember.user_id == user.id,
            )
        )
        assert membership is not None
        role = db.scalar(select(Role).where(Role.id == membership.role_id))
        assert role.name == "BUSINESS_ADMIN"
    finally:
        db.close()

    login_response = client.post(
        "/api/auth/login",
        json={"email": payload["email"], "password": payload["password"]},
    )
    assert login_response.status_code == 200, login_response.text
    assert login_response.json()["user"]["id"] == result["user"]["id"]


def test_registration_rejects_duplicate_email(client):
    payload = _registration_payload()
    first_response = client.post("/api/auth/register", json=payload)
    assert first_response.status_code == 201, first_response.text

    duplicate_response = client.post("/api/auth/register", json=payload)

    assert duplicate_response.status_code == 409
    assert duplicate_response.json()["detail"] == "An account with this email already exists."


@pytest.mark.parametrize(
    "overrides",
    [
        {"email": "not-an-email"},
        {"email": None},
        {"password": None},
        {"password": "short"},
        {"full_name": None},
        {"organization_name": None},
    ],
)
def test_registration_rejects_invalid_or_missing_fields(client, overrides):
    payload = _registration_payload()
    payload.update(overrides)

    response = client.post("/api/auth/register", json=payload)

    assert response.status_code == 422


def test_registration_rejects_malformed_json(client):
    response = client.post(
        "/api/auth/register",
        content='{"email":',
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 422


def test_registration_accepts_maximum_supported_password_length(client):
    payload = _registration_payload(password="x" * 128)

    response = client.post("/api/auth/register", json=payload)

    assert response.status_code == 201, response.text

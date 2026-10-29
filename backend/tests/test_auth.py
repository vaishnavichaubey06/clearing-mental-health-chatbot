
from datetime import datetime, timedelta, timezone

import jwt

from app.core.security import _hasher, create_access_token
from app.core.config import get_settings
from app.models.user import User


def signup(client, email="vaishnavi@example.com", password="StrongPass123"):
    return client.post(
        "/api/auth/signup",
        json={
            "name": "Vaishnavi Chaubey",
            "email": email,
            "password": password,
        },
    )


def test_signup_returns_user_and_token(client):
    response = signup(client)
    assert response.status_code == 201
    data = response.json()
    assert data["user"]["email"] == "vaishnavi@example.com"
    assert data["user"]["name"] == "Vaishnavi Chaubey"
    assert data["token"]
    assert "avatarInitials" in data["user"]
    assert "notifications" in data["user"]


def test_duplicate_email_is_rejected_case_insensitively(client):
    signup(client)
    response = signup(client, email="VAISHNAVI@EXAMPLE.COM")
    assert response.status_code == 409


def test_short_password_is_rejected(client):
    response = signup(client, password="short")
    assert response.status_code == 422


def test_invalid_email_is_rejected(client):
    response = client.post(
        "/api/auth/signup",
        json={"name": "Test User", "email": "not-an-email", "password": "StrongPass123"},
    )
    assert response.status_code == 422


def test_password_is_stored_as_argon2_hash(client, db):
    signup(client)
    user = db.query(User).filter_by(email="vaishnavi@example.com").first()
    assert user is not None
    assert user.password_hash != "StrongPass123"
    assert user.password_hash.startswith("$argon2id$")


def test_login_succeeds(client):
    signup(client)
    response = client.post(
        "/api/auth/login",
        json={"email": "vaishnavi@example.com", "password": "StrongPass123"},
    )
    assert response.status_code == 200
    assert response.json()["token"]


def test_wrong_password_is_rejected(client):
    signup(client)
    response = client.post(
        "/api/auth/login",
        json={"email": "vaishnavi@example.com", "password": "WrongPass123"},
    )
    assert response.status_code == 401
    assert response.json()["error"]["message"] == "Invalid email or password."


def test_unknown_email_uses_same_login_error(client):
    response = client.post(
        "/api/auth/login",
        json={"email": "unknown@example.com", "password": "StrongPass123"},
    )
    assert response.status_code == 401
    assert response.json()["error"]["message"] == "Invalid email or password."


def test_me_requires_token(client):
    response = client.get("/api/auth/me")
    assert response.status_code == 401


def test_me_returns_current_user(client):
    signup(client)
    login = client.post(
        "/api/auth/login",
        json={"email": "vaishnavi@example.com", "password": "StrongPass123"},
    )
    token = login.json()["token"]
    response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.json()["user"]["email"] == "vaishnavi@example.com"


def test_garbage_token_is_rejected(client):
    response = client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer not-a-valid-token"},
    )
    assert response.status_code == 401


def test_token_signed_with_wrong_key_is_rejected(client):
    settings = get_settings()
    token = jwt.encode(
        {
            "sub": "fake-user",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
        },
        "a-different-secret-key-for-testing-only",
        algorithm=settings.jwt_algorithm,
    )
    response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 401


def test_expired_token_is_rejected(client):
    settings = get_settings()
    token = jwt.encode(
        {
            "sub": "fake-user",
            "exp": datetime.now(timezone.utc) - timedelta(minutes=5),
        },
        settings.secret_key,
        algorithm=settings.jwt_algorithm,
    )
    response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 401



def test_token_for_deleted_user_is_rejected(client, db):
    signup(client)
    login = client.post(
        "/api/auth/login",
        json={
            "email": "vaishnavi@example.com",
            "password": "StrongPass123",
        },
    )
    token = login.json()["token"]

    user = db.query(User).filter_by(
        email="vaishnavi@example.com"
    ).first()
    assert user is not None

    db.delete(user)
    db.commit()

    response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 401

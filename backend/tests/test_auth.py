"""Authentication and Authorization Unit and Integration Tests."""
import pytest
from app.security import verify_password, hash_password


def test_password_hashing():
    """Verify Argon2id password hashing and verification."""
    pwd = "SecurePassword2026!"
    hashed = hash_password(pwd)
    assert hashed.startswith("$argon2id$")
    assert verify_password(pwd, hashed) is True
    assert verify_password("WrongPassword", hashed) is False


def test_login_success(client):
    """Test successful login with seeded admin credentials."""
    resp = client.post("/api/auth/login", json={"username": "admin", "password": "AdminRiskIA2026!"})
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["username"] == "admin"


def test_login_failure(client):
    """Test login failure with invalid password."""
    resp = client.post("/api/auth/login", json={"username": "admin", "password": "WrongPassword"})
    assert resp.status_code == 401
    assert "incorrectos" in resp.json()["detail"].lower()


def test_rbac_protection(client, analista_token):
    """Ensure analyst role cannot access admin-only endpoints."""
    headers = {"Authorization": f"Bearer {analista_token}"}
    resp = client.get("/api/users", headers=headers)
    assert resp.status_code == 403
    assert "permiso denegado" in resp.json()["detail"].lower()


def test_rbac_admin_allowed(client, admin_token):
    """Ensure admin can access users endpoint."""
    headers = {"Authorization": f"Bearer {admin_token}"}
    resp = client.get("/api/users", headers=headers)
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)

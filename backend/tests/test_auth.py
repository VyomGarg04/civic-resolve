from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.seed import seed_database
from app.models import Ward


def _login(client: TestClient, email: str, password: str = "DemoPass123!") -> dict:
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_citizen_registration_and_duplicate_email(client: TestClient, db_session: Session) -> None:
    seed_database(db_session)
    ward = db_session.query(Ward).first()

    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": "new.citizen@example.com",
            "password": "StrongPassword123!",
            "full_name": "Priya Sharma",
            "phone": "9876543210",
            "preferred_language": "kn",
            "ward_id": str(ward.id),
            "address_summary": "5th Cross, Indiranagar",
        },
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["user"]["role"] == "citizen"
    assert data["user"]["preferred_language"] == "kn"
    assert data["access_token"]
    assert data["refresh_token"]

    # Duplicate email must fail with 409
    dup = client.post(
        "/api/v1/auth/register",
        json={
            "email": "new.citizen@example.com",
            "password": "StrongPassword123!",
            "full_name": "Priya Duplicate",
        },
    )
    assert dup.status_code == 409


def test_login_invalid_credentials_and_refresh(client: TestClient, db_session: Session) -> None:
    seed_database(db_session)

    bad = client.post(
        "/api/v1/auth/login",
        json={"email": "citizen1@civicresolve.demo", "password": "WrongPassword!"},
    )
    assert bad.status_code == 401

    good = _login(client, "citizen1@civicresolve.demo")
    refresh_resp = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": good["refresh_token"]},
    )
    assert refresh_resp.status_code == 200
    assert refresh_resp.json()["user"]["email"] == "citizen1@civicresolve.demo"


def test_me_endpoint_and_profile_update(client: TestClient, db_session: Session) -> None:
    seed_database(db_session)

    # Unauthenticated blocked
    assert client.get("/api/v1/auth/me").status_code == 401

    tokens = _login(client, "citizen1@civicresolve.demo")
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["role"] == "citizen"

    patched = client.patch(
        "/api/v1/auth/me",
        headers=headers,
        json={"preferred_language": "hi", "full_name": "Updated Citizen 01"},
    )
    assert patched.status_code == 200
    assert patched.json()["preferred_language"] == "hi"
    assert patched.json()["full_name"] == "Updated Citizen 01"


def test_rbac_admin_users_and_deactivation(client: TestClient, db_session: Session) -> None:
    seed_database(db_session)
    ward = db_session.query(Ward).first()

    citizen_tok = _login(client, "citizen1@civicresolve.demo")["access_token"]
    officer_tok = _login(client, "officer.ward1@civicresolve.demo")["access_token"]
    admin_tok = _login(client, "admin@civicresolve.demo")["access_token"]

    # Citizen & Officer must be forbidden from admin user management
    assert client.get("/api/v1/admin/users", headers={"Authorization": f"Bearer {citizen_tok}"}).status_code == 403
    assert client.get("/api/v1/admin/users", headers={"Authorization": f"Bearer {officer_tok}"}).status_code == 403

    # Admin can list users
    users_resp = client.get("/api/v1/admin/users", headers={"Authorization": f"Bearer {admin_tok}"})
    assert users_resp.status_code == 200
    assert len(users_resp.json()) >= 27

    # Admin can create a new officer
    created = client.post(
        "/api/v1/admin/users",
        headers={"Authorization": f"Bearer {admin_tok}"},
        json={
            "email": "new.officer@civicresolve.demo",
            "password": "OfficerPassword123!",
            "full_name": "New Ward Officer",
            "role": "officer",
            "ward_id": str(ward.id),
            "designation": "Junior Inspector",
        },
    )
    assert created.status_code == 201, created.text
    new_user_id = created.json()["id"]
    assert created.json()["role"] == "officer"

    # New officer can log in
    new_off_tok = _login(client, "new.officer@civicresolve.demo", "OfficerPassword123!")["access_token"]
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {new_off_tok}"}).status_code == 200

    # Admin deactivates the officer -> login and /me must now fail with 403
    deact = client.patch(
        f"/api/v1/admin/users/{new_user_id}",
        headers={"Authorization": f"Bearer {admin_tok}"},
        json={"is_active": False},
    )
    assert deact.status_code == 200
    assert deact.json()["is_active"] is False

    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {new_off_tok}"}).status_code == 403
    login_deact = client.post(
        "/api/v1/auth/login",
        json={"email": "new.officer@civicresolve.demo", "password": "OfficerPassword123!"},
    )
    assert login_deact.status_code == 403

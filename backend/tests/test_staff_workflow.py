from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.seed import seed_database
from app.models import Department


def _auth(client: TestClient, email: str) -> dict[str, str]:
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": "DemoPass123!"})
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_staff_sends_verification_request_and_officer_verifies(
    client: TestClient, db_session: Session, tmp_path, monkeypatch
) -> None:
    monkeypatch.setenv("LOCAL_STORAGE_PATH", str(tmp_path))
    from app.core.config import get_settings

    get_settings.cache_clear()
    seed_database(db_session)

    cit_headers = _auth(client, "citizen1@civicresolve.demo")
    off_headers = _auth(client, "officer.ward1@civicresolve.demo")
    san_staff_headers = _auth(client, "staff.sanitation@civicresolve.demo")
    elec_staff_headers = _auth(client, "staff.electrical@civicresolve.demo")
    san_dept = db_session.query(Department).filter_by(code="SAN").first()

    # Citizen submits drain complaint, Officer assigns to Sanitation
    comp = client.post(
        "/api/v1/complaints",
        headers=cit_headers,
        data={"description": "Blocked drain near 5th Cross", "category_slug": "drainage-sewage"},
    ).json()
    cid = comp["id"]

    client.post(
        f"/api/v1/officer/complaints/{cid}/assign",
        headers=off_headers,
        json={"department_id": str(san_dept.id), "reason": "Assigned to Sanitation"},
    )

    # Electrical staff cannot access Sanitation complaint (403)
    assert client.get(f"/api/v1/complaints/{cid}", headers=elec_staff_headers).status_code == 403

    # Sanitation staff starts work -> In Progress
    start = client.post(
        f"/api/v1/staff/complaints/{cid}/start-work",
        headers=san_staff_headers,
        json={"to_status": "In Progress", "remarks": "Sanitation crew on site"},
    )
    assert start.status_code == 200
    assert start.json()["status"] == "In Progress"

    # Sanitation staff uploads resolution evidence & sends verification request -> Awaiting Verification
    req = client.post(
        f"/api/v1/staff/complaints/{cid}/resolution-evidence",
        headers=san_staff_headers,
        data={"description": "Drain cleared and sanitized"},
        files={"evidence_file": ("clean.png", b"\x89PNG\r\n\x1a\nclean", "image/png")},
    )
    assert req.status_code == 200, req.text
    assert req.json()["status"] == "Awaiting Verification"
    ev_id = req.json()["resolution_evidence"][0]["id"]

    # Separation of duties: Staff CANNOT approve/verify their own work (403)
    assert (
        client.post(
            f"/api/v1/officer/complaints/{cid}/verify-resolution",
            headers=san_staff_headers,
            json={"resolution_evidence_id": ev_id, "approve": True},
        ).status_code
        == 403
    )

    # Ward Officer approves verification request -> Resolved
    approved = client.post(
        f"/api/v1/officer/complaints/{cid}/verify-resolution",
        headers=off_headers,
        json={"resolution_evidence_id": ev_id, "approve": True, "remarks": "Verified by Ward Officer"},
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "Resolved"
    get_settings.cache_clear()

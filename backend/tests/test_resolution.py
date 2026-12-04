from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.seed import seed_database
from app.models import Department


def _auth(client: TestClient, email: str) -> dict[str, str]:
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": "DemoPass123!"})
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_resolution_verification_gate_and_reopen(
    client: TestClient, db_session: Session, tmp_path, monkeypatch
) -> None:
    monkeypatch.setenv("LOCAL_STORAGE_PATH", str(tmp_path))
    from app.core.config import get_settings

    get_settings.cache_clear()
    seed_database(db_session)

    cit1_headers = _auth(client, "citizen1@civicresolve.demo")
    cit2_headers = _auth(client, "citizen2@civicresolve.demo")
    off_headers = _auth(client, "officer.ward1@civicresolve.demo")
    san_dept = db_session.query(Department).filter_by(code="SAN").first()

    # Citizen 1 submits a complaint
    comp = client.post(
        "/api/v1/complaints",
        headers=cit1_headers,
        data={"description": "Drain overflowing near 5th Cross", "category_slug": "drainage-sewage"},
    ).json()
    cid = comp["id"]

    # 1. Direct status transition to Resolved MUST fail (400)
    bad_close = client.post(
        f"/api/v1/officer/complaints/{cid}/status",
        headers=off_headers,
        json={"to_status": "Resolved", "remarks": "Trying to bypass evidence"},
    )
    assert bad_close.status_code == 400

    # 2. Invalid transition Submitted -> In Progress MUST fail (400)
    bad_jump = client.post(
        f"/api/v1/officer/complaints/{cid}/status",
        headers=off_headers,
        json={"to_status": "In Progress", "remarks": "Skipping assignment"},
    )
    assert bad_jump.status_code == 400

    # 3. Verification without evidence MUST fail (400)
    no_ev = client.post(
        f"/api/v1/officer/complaints/{cid}/verify-resolution",
        headers=off_headers,
        json={"approve": True},
    )
    assert no_ev.status_code == 400

    # 4. Valid progression: Assign -> In Progress (with internal remark hidden from citizen)
    client.post(
        f"/api/v1/officer/complaints/{cid}/assign",
        headers=off_headers,
        json={"department_id": str(san_dept.id), "reason": "Assigned to Sanitation"},
    )
    prog = client.post(
        f"/api/v1/officer/complaints/{cid}/status",
        headers=off_headers,
        json={"to_status": "In Progress", "remarks": "Internal crew dispatch note", "is_internal": True},
    )
    assert prog.status_code == 200
    assert prog.json()["status"] == "In Progress"

    # Citizen should NOT see internal remark
    cit_view = client.get(f"/api/v1/complaints/{cid}", headers=cit1_headers).json()
    assert all(not h["is_internal"] for h in cit_view["status_history"])

    # 5. Upload resolution evidence -> Awaiting Verification
    ev_resp = client.post(
        f"/api/v1/officer/complaints/{cid}/resolution-evidence",
        headers=off_headers,
        data={"description": "Cleared drain blockage and flushed line"},
        files={"evidence_file": ("after.jpg", b"\xff\xd8\xff\xe0fakejpg", "image/jpeg")},
    )
    assert ev_resp.status_code == 200, ev_resp.text
    assert ev_resp.json()["status"] == "Awaiting Verification"
    ev_id = ev_resp.json()["resolution_evidence"][0]["id"]

    # 6. Officer rejects insufficient evidence -> back to In Progress
    rej_resp = client.post(
        f"/api/v1/officer/complaints/{cid}/verify-resolution",
        headers=off_headers,
        json={
            "resolution_evidence_id": ev_id,
            "approve": False,
            "rejection_reason": "Photo is blurry; please upload clear daylight photo",
        },
    )
    assert rej_resp.status_code == 200
    assert rej_resp.json()["status"] == "In Progress"
    assert rej_resp.json()["resolution_evidence"][0]["verification_status"] == "rejected"

    # 7. Upload new clear evidence & approve -> Resolved with resolved_at
    ev2_resp = client.post(
        f"/api/v1/officer/complaints/{cid}/resolution-evidence",
        headers=off_headers,
        data={"description": "Daylight photo showing clean open drain"},
        files={"evidence_file": ("after_clear.png", b"\x89PNG\r\n\x1a\nfake", "image/png")},
    )
    assert ev2_resp.status_code == 200
    ev2_id = ev2_resp.json()["resolution_evidence"][-1]["id"]

    approve_resp = client.post(
        f"/api/v1/officer/complaints/{cid}/verify-resolution",
        headers=off_headers,
        json={"resolution_evidence_id": ev2_id, "approve": True, "remarks": "Verified clean"},
    )
    assert approve_resp.status_code == 200
    closed = approve_resp.json()
    assert closed["status"] == "Resolved"
    assert closed["resolved_at"] is not None

    # 8. Unrelated citizen cannot reopen (403)
    assert (
        client.post(
            f"/api/v1/complaints/{cid}/reopen",
            headers=cit2_headers,
            json={"reason": "Not my complaint"},
        ).status_code
        == 403
    )

    # 9. Reporting citizen can reopen -> Reopened
    reopen = client.post(
        f"/api/v1/complaints/{cid}/reopen",
        headers=cit1_headers,
        json={"reason": "Drain started overflowing again after rain"},
    )
    assert reopen.status_code == 200
    assert reopen.json()["status"] == "Reopened"
    assert reopen.json()["resolved_at"] is None
    get_settings.cache_clear()

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.seed import seed_database
from app.models import ComplaintCategory, Department


def _auth(client: TestClient, email: str) -> dict[str, str]:
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": "DemoPass123!"})
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_auto_routing_suggestion_and_urgency_escalation(client: TestClient, db_session: Session) -> None:
    seed_database(db_session)
    cit_headers = _auth(client, "citizen1@civicresolve.demo")

    san_dept = db_session.query(Department).filter_by(code="SAN").first()
    elec_dept = db_session.query(Department).filter_by(code="ELEC").first()

    # 1. Drainage complaint with "overflowing" urgency keyword -> Sanitation + critical
    drain_resp = client.post(
        "/api/v1/complaints",
        headers=cit_headers,
        data={
            "description": "Sewage drain overflowing near 5th Cross",
            "category_slug": "drainage-sewage",
            "language": "en",
        },
    )
    assert drain_resp.status_code == 201, drain_resp.text
    drain = drain_resp.json()
    assert drain["suggested_department_id"] == str(san_dept.id)
    assert drain["priority"] == "critical"

    # 2. Streetlight complaint -> Electrical Department
    light_resp = client.post(
        "/api/v1/complaints",
        headers=cit_headers,
        data={
            "description": "Broken streetlight pole #22",
            "category_slug": "streetlight-malfunction",
            "language": "en",
        },
    )
    assert light_resp.status_code == 201, light_resp.text
    assert light_resp.json()["suggested_department_id"] == str(elec_dept.id)


def test_officer_review_assign_and_manual_reassignment_history(client: TestClient, db_session: Session) -> None:
    seed_database(db_session)
    cit_headers = _auth(client, "citizen1@civicresolve.demo")
    off_headers = _auth(client, "officer.ward1@civicresolve.demo")

    san_dept = db_session.query(Department).filter_by(code="SAN").first()
    pwd_dept = db_session.query(Department).filter_by(code="PWD").first()

    comp = client.post(
        "/api/v1/complaints",
        headers=cit_headers,
        data={
            "description": "Drain cover broken near 5th Cross",
            "category_slug": "drainage-sewage",
            "language": "en",
        },
    ).json()
    cid = comp["id"]

    # Officer reviews & verifies AI-extracted details + location
    rev = client.patch(
        f"/api/v1/officer/complaints/{cid}/review",
        headers=off_headers,
        json={"landmark": "5th Cross Main Drain", "officer_verified": True},
    )
    assert rev.status_code == 200
    assert rev.json()["officer_verified"] is True
    assert rev.json()["status"] == "Under Review"
    assert rev.json()["location"]["landmark"] == "5th Cross Main Drain"

    # Officer confirms suggested department (Sanitation)
    assign1 = client.post(
        f"/api/v1/officer/complaints/{cid}/assign",
        headers=off_headers,
        json={
            "department_id": str(san_dept.id),
            "staff_name": "Sanitation Crew A",
            "reason": "Confirmed drain issue",
        },
    )
    assert assign1.status_code == 200
    assert assign1.json()["department_id"] == str(san_dept.id)
    assert assign1.json()["status"] == "Assigned"

    # Officer manually reassigns to Public Works Department
    assign2 = client.post(
        f"/api/v1/officer/complaints/{cid}/assign",
        headers=off_headers,
        json={
            "department_id": str(pwd_dept.id),
            "staff_name": "PWD Slab Team",
            "reason": "Requires concrete slab replacement",
        },
    )
    assert assign2.status_code == 200
    assert assign2.json()["department_id"] == str(pwd_dept.id)

    # Full assignment history preserved (auto_suggested -> officer_confirmed -> manual_reassignment)
    hist = client.get(f"/api/v1/officer/complaints/{cid}/assignments", headers=off_headers)
    assert hist.status_code == 200
    types = [h["assignment_type"] for h in hist.json()]
    assert types == ["auto_suggested", "officer_confirmed", "manual_reassignment"]


def test_admin_routing_rule_change_affects_new_complaints(client: TestClient, db_session: Session) -> None:
    seed_database(db_session)
    admin_headers = _auth(client, "admin@civicresolve.demo")
    cit_headers = _auth(client, "citizen1@civicresolve.demo")

    other_cat = db_session.query(ComplaintCategory).filter_by(slug="other-civic").first()
    pwd_dept = db_session.query(Department).filter_by(code="PWD").first()

    # Admin updates routing rule for 'other-civic' -> PWD
    rule_resp = client.post(
        "/api/v1/admin/routing-rules",
        headers=admin_headers,
        json={
            "category_id": str(other_cat.id),
            "department_id": str(pwd_dept.id),
            "rule_priority": 200,
        },
    )
    assert rule_resp.status_code == 201

    comp = client.post(
        "/api/v1/complaints",
        headers=cit_headers,
        data={
            "description": "Damaged park bench",
            "category_slug": "other-civic",
            "language": "en",
        },
    ).json()
    assert comp["suggested_department_id"] == str(pwd_dept.id)

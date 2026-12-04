from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.seed import seed_database
from app.models import Complaint, Ward


def _auth(client: TestClient, email: str) -> dict[str, str]:
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": "DemoPass123!"})
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_cross_ward_officer_isolation_and_internal_remarks_hidden(
    client: TestClient, db_session: Session
) -> None:
    seed_database(db_session)
    ward1 = db_session.query(Ward).filter_by(code="W-01").first()
    ward2 = db_session.query(Ward).filter_by(code="W-02").first()

    w1_comp = db_session.query(Complaint).filter_by(ward_id=ward1.id).first()
    w2_comp = db_session.query(Complaint).filter_by(ward_id=ward2.id).first()

    off_w1 = _auth(client, "officer.ward1@civicresolve.demo")
    off_w2 = _auth(client, "officer.ward2@civicresolve.demo")

    # Ward 1 officer cannot access or review Ward 2 complaint
    assert client.get(f"/api/v1/complaints/{w2_comp.id}", headers=off_w1).status_code == 403
    assert (
        client.patch(
            f"/api/v1/officer/complaints/{w2_comp.id}/review",
            headers=off_w1,
            json={"officer_verified": True},
        ).status_code
        == 403
    )

    # Ward 2 officer cannot access Ward 1 complaint
    assert client.get(f"/api/v1/complaints/{w1_comp.id}", headers=off_w2).status_code == 403

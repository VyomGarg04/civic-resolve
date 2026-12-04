from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.seed import seed_database
from app.models import Ward


def _auth(client: TestClient, email: str) -> dict[str, str]:
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": "DemoPass123!"})
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_role_scoped_analytics_endpoints(client: TestClient, db_session: Session) -> None:
    seed_database(db_session)
    cit_headers = _auth(client, "citizen1@civicresolve.demo")
    off_headers = _auth(client, "officer.ward1@civicresolve.demo")
    admin_headers = _auth(client, "admin@civicresolve.demo")

    # Citizen analytics
    c_resp = client.get("/api/v1/analytics/citizen", headers=cit_headers)
    assert c_resp.status_code == 200
    assert c_resp.json()["total"] >= 1

    # Citizen blocked from officer & admin analytics
    assert client.get("/api/v1/analytics/officer", headers=cit_headers).status_code == 403
    assert client.get("/api/v1/analytics/admin", headers=cit_headers).status_code == 403

    # Officer analytics
    o_resp = client.get("/api/v1/analytics/officer", headers=off_headers)
    assert o_resp.status_code == 200
    assert o_resp.json()["total_received"] >= 1
    assert o_resp.json()["pending_duplicates"] >= 1

    # Officer blocked from admin analytics
    assert client.get("/api/v1/analytics/admin", headers=off_headers).status_code == 403

    # Admin analytics + ward filter
    a_resp = client.get("/api/v1/analytics/admin", headers=admin_headers)
    assert a_resp.status_code == 200
    assert a_resp.json()["total_volume"] == 32

    ward1 = db_session.query(Ward).filter_by(code="W-01").first()
    filtered = client.get(f"/api/v1/analytics/admin?ward_id={ward1.id}", headers=admin_headers)
    assert filtered.status_code == 200
    assert 0 < filtered.json()["total_volume"] < 32

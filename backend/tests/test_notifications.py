from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.seed import seed_database
from app.models import Department


def _auth(client: TestClient, email: str) -> dict[str, str]:
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": "DemoPass123!"})
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_notifications_grounded_lifecycle_and_merged_recipients(
    client: TestClient, db_session: Session, monkeypatch, tmp_path
) -> None:
    monkeypatch.setenv("LOCAL_STORAGE_PATH", str(tmp_path))
    from app.core.config import get_settings

    get_settings.cache_clear()
    seed_database(db_session)

    # Mock TTS to verify audio_url generation without external network
    monkeypatch.setattr(
        "app.services.notification_service._synthesize_notification_audio",
        lambda text, lang: "/storage/notifications/mock.mp3",
    )

    cit1_headers = _auth(client, "citizen1@civicresolve.demo")
    cit2_headers = _auth(client, "citizen2@civicresolve.demo")
    off_headers = _auth(client, "officer.ward1@civicresolve.demo")
    san_dept = db_session.query(Department).filter_by(code="SAN").first()
    elec_dept = db_session.query(Department).filter_by(code="ELEC").first()

    # Citizen 1 submits complaint
    c1 = client.post(
        "/api/v1/complaints",
        headers=cit1_headers,
        data={
            "description": "Drain overflowing near 5th Cross",
            "category_slug": "drainage-sewage",
            "latitude": "12.9786",
            "longitude": "77.6410",
            "landmark": "5th Cross",
        },
    ).json()
    cid = c1["id"]
    ref = c1["reference_code"]

    # Check Citizen 1 received submission notification grounded in ref code + audio_url
    n_c1 = client.get("/api/v1/notifications", headers=cit1_headers).json()
    assert any(ref in n["message_text"] and n["event_type"] == "complaint_submitted" for n in n_c1)
    assert n_c1[0]["audio_url"] == "/storage/notifications/mock.mp3"

    # Citizen 2 cannot mark Citizen 1's notification read
    assert (
        client.patch(f"/api/v1/notifications/{n_c1[0]['id']}/read", headers=cit2_headers).status_code
        == 403
    )

    # Citizen 1 marks their notification read
    read_resp = client.patch(f"/api/v1/notifications/{n_c1[0]['id']}/read", headers=cit1_headers)
    assert read_resp.status_code == 200
    assert read_resp.json()["is_read"] is True

    # Assign -> Reassign -> Request Info -> Status In Progress -> Resolution Evidence -> Verify Close
    client.post(
        f"/api/v1/officer/complaints/{cid}/assign",
        headers=off_headers,
        json={"department_id": str(san_dept.id), "reason": "Initial assignment"},
    )
    client.post(
        f"/api/v1/officer/complaints/{cid}/assign",
        headers=off_headers,
        json={"department_id": str(elec_dept.id), "reason": "Department change"},
    )
    client.post(
        f"/api/v1/officer/complaints/{cid}/request-info",
        headers=off_headers,
        json={"message": "Please share nearest pole number"},
    )
    client.post(
        f"/api/v1/officer/complaints/{cid}/status",
        headers=off_headers,
        json={"to_status": "In Progress", "remarks": "Crew dispatched"},
    )
    ev_resp = client.post(
        f"/api/v1/officer/complaints/{cid}/resolution-evidence",
        headers=off_headers,
        data={"description": "Cleaned drain and restored flow"},
        files={"evidence_file": ("done.jpg", b"\xff\xd8\xff\xe0jpg", "image/jpeg")},
    )
    ev_id = ev_resp.json()["resolution_evidence"][0]["id"]
    client.post(
        f"/api/v1/officer/complaints/{cid}/verify-resolution",
        headers=off_headers,
        json={"resolution_evidence_id": ev_id, "approve": True},
    )

    all_notifs = client.get("/api/v1/notifications", headers=cit1_headers).json()
    event_types = {n["event_type"] for n in all_notifs}
    assert {
        "complaint_submitted",
        "complaint_assigned",
        "department_changed",
        "info_requested",
        "status_changed",
        "resolution_submitted",
        "complaint_resolved",
    }.issubset(event_types)
    get_settings.cache_clear()

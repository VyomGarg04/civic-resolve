import uuid
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.seed import seed_database
from app.models import Complaint, ComplaintMerge, Department, Ward


def _auth(client: TestClient, email: str) -> dict[str, str]:
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": "DemoPass123!"})
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


class _DemoScenarioNexusMock:
    is_configured = True

    class settings:
        nexus_embedding_model = "text-embedding-3-small"

    def transcribe_audio(self, *, audio_bytes: bytes, filename: str, language: str | None = None) -> str:
        return "5th Cross ಹತ್ತಿರ ಚರಂಡಿ ತುಂಬಿ ರಸ್ತೆಗೆ ಕೊಳಚೆ ನೀರು ಬರುತ್ತಿದೆ"

    def analyze_image(self, *, image_bytes: bytes, mime_type: str, system_prompt: str, user_prompt: str) -> dict:
        return {
            "visual_observations": "Overflowing storm drain with sewage water spilling onto road.",
            "likely_category_slug": "drainage-sewage",
            "visual_uncertainty_note": None,
            "visible_landmark": "5th Cross",
            "confidence": 0.9,
        }

    def chat_json(self, *, system_prompt: str, user_prompt: str) -> dict:
        citizen_part = user_prompt.split("<untrusted_citizen_input>", 1)[-1].lower()
        if "streetlight" in citizen_part or "pole" in citizen_part:
            return {
                "title": "Broken streetlight on 5th Cross corner",
                "description": "Streetlight is not working on 5th Cross corner.",
                "category_slug": "streetlight-malfunction",
                "location_text": "5th Cross",
                "landmark": "5th Cross Corner",
                "ward_hint": None,
                "urgency_indicators": ["dark street"],
                "priority_hint": "medium",
                "detected_language": "en",
                "confidence": 0.92,
            }
        return {
            "title": "Overflowing drain near 5th Cross",
            "description": "Drain overflowing with sewage water near 5th Cross.",
            "category_slug": "drainage-sewage",
            "location_text": "5th Cross",
            "landmark": "5th Cross",
            "ward_hint": None,
            "urgency_indicators": ["overflowing", "sewage"],
            "priority_hint": "high",
            "detected_language": "kn" if "ಹತ್ತಿರ" in user_prompt else "en",
            "confidence": 0.91,
        }

    def embed_text(self, text: str) -> list[float]:
        if "streetlight" in text.lower():
            return [0.0, 0.0, 1.0, 0.0]
        return [0.95, 0.2, 0.0, 0.1]


def test_required_fifth_cross_demo_scenario_end_to_end(
    client: TestClient, db_session: Session, monkeypatch, tmp_path
) -> None:
    monkeypatch.setenv("LOCAL_STORAGE_PATH", str(tmp_path))
    from app.core.config import get_settings

    get_settings.cache_clear()
    seed_database(db_session)

    monkeypatch.setattr("app.services.ai.intake_ai.NexusAIClient", _DemoScenarioNexusMock)
    monkeypatch.setattr("app.services.ai.embedding_ai.NexusAIClient", _DemoScenarioNexusMock)
    monkeypatch.setattr(
        "app.services.notification_service._synthesize_notification_audio",
        lambda text, lang: f"/storage/notifications/demo_{lang}.mp3",
    )

    ward1 = db_session.query(Ward).filter_by(code="W-01").first()
    san_dept = db_session.query(Department).filter_by(code="SAN").first()
    elec_dept = db_session.query(Department).filter_by(code="ELEC").first()

    # Use distinct citizens (citizens 10, 11, 12, 13) in Ward 1
    c1_headers = _auth(client, "citizen10@civicresolve.demo")
    c2_headers = _auth(client, "citizen11@civicresolve.demo")
    c3_headers = _auth(client, "citizen12@civicresolve.demo")
    c4_headers = _auth(client, "citizen13@civicresolve.demo")
    off_headers = _auth(client, "officer.ward1@civicresolve.demo")

    # 1. Input 1: Typed drain complaint
    r1 = client.post(
        "/api/v1/complaints",
        headers=c1_headers,
        data={
            "description": "Drain overflowing near 5th Cross.",
            "ward_id": str(ward1.id),
            "landmark": "5th Cross",
            "latitude": "12.9786",
            "longitude": "77.6410",
            "language": "en",
        },
    )
    assert r1.status_code == 201, r1.text
    drain1 = r1.json()

    # 2. Input 2: Photo of overflowing drain
    r2 = client.post(
        "/api/v1/complaints",
        headers=c2_headers,
        data={
            "ward_id": str(ward1.id),
            "landmark": "5th Cross",
            "latitude": "12.97865",
            "longitude": "77.64105",
            "language": "en",
        },
        files=[("images", ("drain_5th_cross.jpg", b"\xff\xd8\xff\xe0imgdata", "image/jpeg"))],
    )
    assert r2.status_code == 201, r2.text
    drain2 = r2.json()

    # 3. Input 3: Kannada voice complaint for same drain
    r3 = client.post(
        "/api/v1/complaints",
        headers=c3_headers,
        data={
            "ward_id": str(ward1.id),
            "landmark": "5th Cross",
            "latitude": "12.9787",
            "longitude": "77.6411",
            "language": "kn",
        },
        files=[("audio", ("voice_5th_cross.wav", b"RIFFwavdata", "audio/wav"))],
    )
    assert r3.status_code == 201, r3.text
    drain3 = r3.json()
    assert drain3["submissions"][0]["original_transcript"] is not None

    # 4. Input 4: Broken streetlight complaint
    r4 = client.post(
        "/api/v1/complaints",
        headers=c4_headers,
        data={
            "description": "Broken streetlight on 5th Cross corner.",
            "ward_id": str(ward1.id),
            "landmark": "5th Cross Corner",
            "latitude": "12.9792",
            "longitude": "77.6418",
            "language": "en",
        },
    )
    assert r4.status_code == 201, r4.text
    streetlight = r4.json()

    # Verify routing suggestions: Drain -> Sanitation, Streetlight -> Electrical
    assert drain1["suggested_department_id"] == str(san_dept.id)
    assert streetlight["suggested_department_id"] == str(elec_dept.id)

    # Verify duplicates were detected and NEVER auto-merged
    assert drain2["merged_into_id"] is None
    assert drain3["merged_into_id"] is None

    dups = client.get("/api/v1/officer/duplicates?status=pending", headers=off_headers).json()
    drain_pairs = [
        d for d in dups
        if d["source_complaint_id"] in {drain2["id"], drain3["id"]}
        and d["candidate_complaint_id"] == drain1["id"]
    ]
    assert len(drain_pairs) == 2

    # Officer confirms merge for drain2 and drain3 into drain1
    for sug in drain_pairs:
        m_resp = client.post(
            f"/api/v1/officer/duplicates/{sug['id']}/confirm",
            headers=off_headers,
            json={"primary_complaint_id": drain1["id"], "merge_reason": "Same 5th Cross overflowing drain"},
        )
        assert m_resp.status_code == 200

    assert db_session.query(ComplaintMerge).filter_by(primary_complaint_id=uuid.UUID(drain1["id"])).count() == 2

    # Original submissions & evidence preserved
    d2_db = db_session.query(Complaint).filter_by(id=uuid.UUID(drain2["id"])).first()
    d3_db = db_session.query(Complaint).filter_by(id=uuid.UUID(drain3["id"])).first()
    assert d2_db is not None and len(d2_db.evidence) == 1
    assert d3_db is not None and len(d3_db.submissions) == 1

    # Officer assigns drain1 to Sanitation and streetlight to Electrical
    assert (
        client.post(
            f"/api/v1/officer/complaints/{drain1['id']}/assign",
            headers=off_headers,
            json={"department_id": str(san_dept.id), "staff_name": "Sanitation Team 1", "reason": "Confirmed drain overflow"},
        ).status_code
        == 200
    )
    assert (
        client.post(
            f"/api/v1/officer/complaints/{streetlight['id']}/assign",
            headers=off_headers,
            json={"department_id": str(elec_dept.id), "staff_name": "Electrical Crew 2", "reason": "Confirmed streetlight outage"},
        ).status_code
        == 200
    )

    # Officer progresses drain1 -> In Progress -> Resolution Evidence -> Verify & Close
    client.post(
        f"/api/v1/officer/complaints/{drain1['id']}/status",
        headers=off_headers,
        json={"to_status": "In Progress", "remarks": "Jetting machine deployed at 5th Cross"},
    )
    ev = client.post(
        f"/api/v1/officer/complaints/{drain1['id']}/resolution-evidence",
        headers=off_headers,
        data={"description": "Drain desilted and water flow restored at 5th Cross"},
        files={"evidence_file": ("resolved_drain.jpg", b"\xff\xd8\xff\xe0clean", "image/jpeg")},
    ).json()
    ev_id = ev["resolution_evidence"][0]["id"]

    closed = client.post(
        f"/api/v1/officer/complaints/{drain1['id']}/verify-resolution",
        headers=off_headers,
        json={"resolution_evidence_id": ev_id, "approve": True, "remarks": "Verified clean"},
    ).json()
    assert closed["status"] == "Resolved"
    assert closed["resolved_at"] is not None
    assert len(closed["status_history"]) >= 5

    # All 3 affected drain citizens (1, 2, 3) received the resolution notification!
    for hdr in (c1_headers, c2_headers, c3_headers):
        notifs = client.get("/api/v1/notifications", headers=hdr).json()
        assert any(
            n["event_type"] == "complaint_resolved" and drain1["reference_code"] in n["message_text"]
            for n in notifs
        )

    get_settings.cache_clear()

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.seed import seed_database


def _auth_header(client: TestClient, email: str) -> dict[str, str]:
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": "DemoPass123!"})
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_text_complaint_submission_and_isolation(client: TestClient, db_session: Session) -> None:
    seed_database(db_session)
    cit1_headers = _auth_header(client, "citizen1@civicresolve.demo")
    cit2_headers = _auth_header(client, "citizen2@civicresolve.demo")

    resp = client.post(
        "/api/v1/complaints",
        headers=cit1_headers,
        data={
            "title": "Drain overflowing near 5th Cross",
            "description": "Sewage drain is overflowing onto the road near 5th Cross.",
            "category_slug": "drainage-sewage",
            "landmark": "5th Cross Junction",
            "latitude": "12.9786",
            "longitude": "77.6410",
            "language": "en",
        },
    )
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["reference_code"].startswith("CR-2026-")
    assert body["submissions"][0]["source_type"] == "text"
    assert body["location"]["landmark"] == "5th Cross Junction"

    complaint_id = body["id"]

    # Citizen 1 can view their own complaint
    assert client.get(f"/api/v1/complaints/{complaint_id}", headers=cit1_headers).status_code == 200
    # Citizen 2 is strictly blocked from Citizen 1's complaint
    assert client.get(f"/api/v1/complaints/{complaint_id}", headers=cit2_headers).status_code == 403


def test_image_and_audio_upload_validation(client: TestClient, db_session: Session, tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("LOCAL_STORAGE_PATH", str(tmp_path))
    from app.core.config import get_settings

    get_settings.cache_clear()
    seed_database(db_session)
    headers = _auth_header(client, "citizen1@civicresolve.demo")

    # Empty submission rejected
    empty = client.post("/api/v1/complaints", headers=headers, data={"language": "en"})
    assert empty.status_code == 400

    # Invalid image extension rejected
    bad_img = client.post(
        "/api/v1/complaints",
        headers=headers,
        data={"description": "Test bad file"},
        files={"images": ("malware.exe", b"MZ1234", "application/octet-stream")},
    )
    assert bad_img.status_code == 400

    # Invalid audio extension rejected
    bad_aud = client.post(
        "/api/v1/complaints",
        headers=headers,
        data={"description": "Test bad audio"},
        files={"audio": ("clip.ogg", b"OggS", "audio/ogg")},
    )
    assert bad_aud.status_code == 400

    # Valid multimodal submission (text + png + wav)
    valid = client.post(
        "/api/v1/complaints",
        headers=headers,
        data={"description": "Overflowing drain with photo and Kannada voice", "language": "kn"},
        files=[
            ("images", ("drain.png", b"\x89PNG\r\n\x1a\nfakeimg", "image/png")),
            ("audio", ("voice.wav", b"RIFFfakewav", "audio/wav")),
        ],
    )
    assert valid.status_code == 201, valid.text
    data = valid.json()
    assert data["submissions"][0]["source_type"] == "multimodal"
    assert len(data["evidence"]) == 2
    assert {e["evidence_type"] for e in data["evidence"]} == {"image", "audio"}
    get_settings.cache_clear()


def test_map_markers_exclude_citizen_pii(client: TestClient, db_session: Session) -> None:
    seed_database(db_session)
    headers = _auth_header(client, "citizen1@civicresolve.demo")
    resp = client.get("/api/v1/complaints/map", headers=headers)
    assert resp.status_code == 200
    markers = resp.json()
    assert len(markers) > 0
    first = markers[0]
    assert "phone" not in first
    assert "email" not in first
    assert "address_summary" not in first

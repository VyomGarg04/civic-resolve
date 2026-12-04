from datetime import timedelta
import uuid
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.base import utc_now
from app.db.seed import seed_database
from app.models import (
    Citizen,
    Complaint,
    ComplaintCategory,
    ComplaintLocation,
    ComplaintMerge,
    ComplaintSubmission,
    DuplicateSuggestion,
    Ward,
)
from app.models.enums import DuplicateStatus, LocationSource, SourceType
from app.services.ai.embedding_ai import generate_complaint_embedding
from app.services.duplicate_service import detect_duplicates_for_complaint


def _auth(client: TestClient, email: str) -> dict[str, str]:
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": "DemoPass123!"})
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def _make_complaint(
    db: Session,
    *,
    citizen: Citizen,
    category: ComplaintCategory,
    ward: Ward,
    title: str,
    desc: str,
    lat: float | None = None,
    lng: float | None = None,
    landmark: str | None = None,
    days_ago: int = 0,
) -> Complaint:
    created = utc_now() - timedelta(days=days_ago)
    vec, _ = generate_complaint_embedding(f"{title}. {desc}. {landmark or ''}")
    comp = Complaint(
        reference_code=f"CR-TEST-{uuid.uuid4().hex[:6].upper()}",
        title=title,
        description=desc,
        category_id=category.id,
        ward_id=ward.id,
        primary_citizen_id=citizen.id,
        created_at=created,
        updated_at=created,
    )
    db.add(comp)
    db.flush()
    db.add(
        ComplaintSubmission(
            complaint_id=comp.id,
            citizen_id=citizen.id,
            source_type=SourceType.TEXT,
            raw_text=desc,
            embedding_vector=vec,
            submitted_at=created,
        )
    )
    if lat is not None or landmark is not None:
        db.add(
            ComplaintLocation(
                complaint_id=comp.id,
                landmark=landmark,
                latitude=lat,
                longitude=lng,
                location_source=LocationSource.USER_PIN,
            )
        )
    db.flush()
    return comp


def test_duplicate_detection_rules_and_gates(db_session: Session) -> None:
    seed_database(db_session)
    wards = db_session.query(Ward).order_by(Ward.code.asc()).all()
    w1, w2 = wards[0], wards[1]
    drain_cat = db_session.query(ComplaintCategory).filter_by(slug="drainage-sewage").first()
    light_cat = db_session.query(ComplaintCategory).filter_by(slug="streetlight-malfunction").first()
    cit = db_session.query(Citizen).first()

    # Base complaint on 5th Cross in Ward 1
    base = _make_complaint(
        db_session,
        citizen=cit,
        category=drain_cat,
        ward=w1,
        title="Drain overflowing near 5th Cross",
        desc="Drain overflowing near 5th Cross causing waterlogging.",
        lat=12.9786,
        lng=77.6410,
        landmark="5th Cross",
        days_ago=1,
    )

    # 1. Same location, same category, similar description -> SHOULD detect
    dup = _make_complaint(
        db_session,
        citizen=cit,
        category=drain_cat,
        ward=w1,
        title="Water and sewage overflowing on 5th Cross",
        desc="Sewage and drain overflowing on 5th Cross road.",
        lat=12.9787,
        lng=77.6411,
        landmark="5th Cross",
        days_ago=0,
    )
    found = detect_duplicates_for_complaint(db_session, dup)
    assert any(s.candidate_complaint_id == base.id for s in found)
    # Never auto-merged!
    assert dup.merged_into_id is None

    # 2. Different category -> NOT detected
    diff_cat = _make_complaint(
        db_session,
        citizen=cit,
        category=light_cat,
        ward=w1,
        title="Drain overflowing near 5th Cross",
        desc="Drain overflowing near 5th Cross",
        lat=12.9786,
        lng=77.6410,
        landmark="5th Cross",
        days_ago=0,
    )
    assert not any(
        s.candidate_complaint_id == base.id for s in detect_duplicates_for_complaint(db_session, diff_cat)
    )

    # 3. Different ward -> NOT detected
    diff_ward = _make_complaint(
        db_session,
        citizen=cit,
        category=drain_cat,
        ward=w2,
        title="Drain overflowing near 5th Cross",
        desc="Drain overflowing near 5th Cross",
        lat=12.9786,
        lng=77.6410,
        landmark="5th Cross",
        days_ago=0,
    )
    assert not any(
        s.candidate_complaint_id == base.id for s in detect_duplicates_for_complaint(db_session, diff_ward)
    )

    # 4. Outside 7-day window -> NOT detected
    old_base = _make_complaint(
        db_session,
        citizen=cit,
        category=drain_cat,
        ward=w1,
        title="Old drain overflowing near 9th Main",
        desc="Old drain overflowing near 9th Main",
        lat=12.9700,
        lng=77.6300,
        landmark="9th Main",
        days_ago=10,
    )
    new_nine = _make_complaint(
        db_session,
        citizen=cit,
        category=drain_cat,
        ward=w1,
        title="Drain overflowing near 9th Main",
        desc="Drain overflowing near 9th Main",
        lat=12.9700,
        lng=77.6300,
        landmark="9th Main",
        days_ago=0,
    )
    assert not any(
        s.candidate_complaint_id == old_base.id for s in detect_duplicates_for_complaint(db_session, new_nine)
    )


def test_officer_confirm_merge_and_reject_workflow(client: TestClient, db_session: Session) -> None:
    seed_database(db_session)
    off_headers = _auth(client, "officer.ward1@civicresolve.demo")
    cit_headers = _auth(client, "citizen1@civicresolve.demo")

    # Citizen cannot access officer duplicates endpoint
    assert client.get("/api/v1/officer/duplicates", headers=cit_headers).status_code == 403

    # Officer views pending duplicate suggestions (seeded 5th Cross pair)
    dups_resp = client.get("/api/v1/officer/duplicates", headers=off_headers)
    assert dups_resp.status_code == 200
    suggestions = dups_resp.json()
    assert len(suggestions) >= 1
    sug = suggestions[0]
    sug_id = sug["id"]
    primary_id = sug["candidate_complaint"]["id"]
    secondary_id = sug["source_complaint"]["id"]

    # Confirm merge
    merge_resp = client.post(
        f"/api/v1/officer/duplicates/{sug_id}/confirm",
        headers=off_headers,
        json={"primary_complaint_id": primary_id, "merge_reason": "Same 5th Cross drain"},
    )
    assert merge_resp.status_code == 200, merge_resp.text
    assert merge_resp.json()["primary_complaint_id"] == primary_id
    assert merge_resp.json()["merged_complaint_id"] == secondary_id

    # Original complaint and its submissions are preserved (never deleted)
    sec = db_session.query(Complaint).filter(Complaint.id == uuid.UUID(secondary_id)).first()
    assert sec is not None
    assert str(sec.merged_into_id) == primary_id
    assert len(sec.submissions) >= 1
    assert db_session.query(ComplaintMerge).count() == 1

    # Create another suggestion between two distinct complaints and reject it
    third = (
        db_session.query(Complaint)
        .filter(Complaint.id.notin_([sec.id, uuid.UUID(primary_id)]))
        .first()
    )
    other_sug = DuplicateSuggestion(
        source_complaint_id=third.id,
        candidate_complaint_id=uuid.UUID(primary_id),
        similarity_score=0.66,
        match_reasons=["Test rejection"],
        status=DuplicateStatus.PENDING,
    )
    db_session.add(other_sug)
    db_session.commit()

    rej_resp = client.post(
        f"/api/v1/officer/duplicates/{other_sug.id}/reject",
        headers=off_headers,
        json={"reason": "Distinct issue location"},
    )
    assert rej_resp.status_code == 200
    assert rej_resp.json()["status"] == "rejected"

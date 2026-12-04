from datetime import timedelta, timezone
import math
import re
import uuid
from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.db.base import utc_now
from app.models import (
    Complaint,
    ComplaintMerge,
    ComplaintStatusHistory,
    DuplicateSuggestion,
    User,
)
from app.models.enums import ComplaintStatus, DuplicateStatus
from app.services.audit_service import record_audit_log

DUPLICATE_WINDOW_DAYS = 7
DUPLICATE_SCORE_THRESHOLD = 0.55

_STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "in", "on", "at", "near",
    "of", "to", "for", "and", "or", "with", "this", "that", "there", "here",
}


def haversine_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance in meters between two WGS84 coordinates."""
    r = 6_371_000.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def cosine_similarity(v1: list[float] | None, v2: list[float] | None) -> float:
    """Compute cosine similarity in [0, 1] between two equal-length vectors."""
    if not v1 or not v2 or len(v1) != len(v2):
        return 0.0
    dot = sum(a * b for a, b in zip(v1, v2))
    n1 = math.sqrt(sum(a * a for a in v1))
    n2 = math.sqrt(sum(b * b for b in v2))
    if n1 == 0 or n2 == 0:
        return 0.0
    return max(0.0, min(1.0, dot / (n1 * n2)))


def _tokens(text: str) -> set[str]:
    words = set(re.findall(r"[a-z0-9]+", text.lower()))
    return {w for w in words if w not in _STOPWORDS and len(w) > 1}


def lexical_similarity(text1: str, text2: str) -> float:
    """Compute token Jaccard similarity between two complaint texts."""
    t1, t2 = _tokens(text1), _tokens(text2)
    if not t1 or not t2:
        return 0.0
    return len(t1 & t2) / len(t1 | t2)


def _as_utc(dt):
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def detect_duplicates_for_complaint(db: Session, new_complaint: Complaint) -> list[DuplicateSuggestion]:
    """Scan complaints within a 7-day window and create pending DuplicateSuggestions.

    Never automatically merges complaints.
    """
    ref_time = _as_utc(new_complaint.created_at)
    window_start = ref_time - timedelta(days=DUPLICATE_WINDOW_DAYS)

    query = (
        db.query(Complaint)
        .options(joinedload(Complaint.location), joinedload(Complaint.submissions))
        .filter(
            Complaint.id != new_complaint.id,
            Complaint.merged_into_id.is_(None),
            Complaint.status != ComplaintStatus.REJECTED,
            Complaint.category_id == new_complaint.category_id,
            Complaint.created_at >= window_start,
        )
    )
    if new_complaint.ward_id is not None:
        query = query.filter(
            (Complaint.ward_id == new_complaint.ward_id) | (Complaint.ward_id.is_(None))
        )

    candidates = query.all()
    if not candidates:
        return []

    new_loc = new_complaint.location
    new_vec = new_complaint.submissions[0].embedding_vector if new_complaint.submissions else None
    new_text = " ".join(
        filter(
            None,
            [
                new_complaint.title,
                new_complaint.description,
                new_loc.landmark if new_loc else None,
                new_loc.address_text if new_loc else None,
            ],
        )
    )

    suggestions: list[DuplicateSuggestion] = []
    for cand in candidates:
        cand_created = _as_utc(cand.created_at)
        if abs((ref_time - cand_created).total_seconds()) > DUPLICATE_WINDOW_DAYS * 86400:
            continue

        cand_loc = cand.location
        cand_vec = cand.submissions[0].embedding_vector if cand.submissions else None
        cand_text = " ".join(
            filter(
                None,
                [
                    cand.title,
                    cand.description,
                    cand_loc.landmark if cand_loc else None,
                    cand_loc.address_text if cand_loc else None,
                ],
            )
        )

        sem_sim = cosine_similarity(new_vec, cand_vec)
        lex_sim = lexical_similarity(new_text, cand_text)

        distance_m: float | None = None
        geo_sim: float | None = None
        if (
            new_loc
            and cand_loc
            and new_loc.latitude is not None
            and new_loc.longitude is not None
            and cand_loc.latitude is not None
            and cand_loc.longitude is not None
        ):
            distance_m = round(
                haversine_meters(
                    new_loc.latitude, new_loc.longitude, cand_loc.latitude, cand_loc.longitude
                ),
                1,
            )
            if distance_m <= 50.0:
                geo_sim = 1.0
            elif distance_m >= 500.0:
                geo_sim = 0.0
            else:
                geo_sim = 1.0 - ((distance_m - 50.0) / 450.0)

        if geo_sim is not None:
            score = round(0.45 * sem_sim + 0.25 * lex_sim + 0.30 * geo_sim, 3)
        else:
            score = round(0.60 * sem_sim + 0.40 * lex_sim, 3)

        if score < DUPLICATE_SCORE_THRESHOLD:
            continue

        reasons: list[str] = ["Same complaint category", "Submitted within 7-day window"]
        if new_complaint.ward_id and cand.ward_id == new_complaint.ward_id:
            reasons.append("Same municipal ward")
        if distance_m is not None and distance_m <= 250.0:
            reasons.append(f"Geographic proximity ({distance_m}m apart)")
        if sem_sim >= 0.6 or lex_sim >= 0.35:
            reasons.append(f"Similar issue description (semantic={sem_sim:.2f}, lexical={lex_sim:.2f})")

        existing = (
            db.query(DuplicateSuggestion)
            .filter(
                DuplicateSuggestion.source_complaint_id == new_complaint.id,
                DuplicateSuggestion.candidate_complaint_id == cand.id,
            )
            .first()
        )
        if existing:
            continue

        suggestion = DuplicateSuggestion(
            source_complaint_id=new_complaint.id,
            candidate_complaint_id=cand.id,
            similarity_score=score,
            distance_meters=distance_m,
            match_reasons=reasons,
            status=DuplicateStatus.PENDING,
        )
        db.add(suggestion)
        suggestions.append(suggestion)

    return suggestions


def confirm_duplicate_merge(
    db: Session,
    *,
    suggestion_id: uuid.UUID,
    officer_user: User,
    primary_complaint_id: uuid.UUID | None = None,
    merge_reason: str | None = None,
) -> ComplaintMerge:
    """Confirm a duplicate suggestion and merge secondary complaint into primary.

    Preserves all original ComplaintSubmission and UploadedEvidence records.
    """
    if not officer_user.officer_profile:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Officer profile required")

    suggestion = (
        db.query(DuplicateSuggestion)
        .filter(DuplicateSuggestion.id == suggestion_id)
        .first()
    )
    if not suggestion:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Duplicate suggestion not found")
    if suggestion.status != DuplicateStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Duplicate suggestion already {suggestion.status.value}",
        )

    source = db.query(Complaint).filter(Complaint.id == suggestion.source_complaint_id).first()
    candidate = db.query(Complaint).filter(Complaint.id == suggestion.candidate_complaint_id).first()
    if not source or not candidate:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Linked complaint not found")

    # Ward scope check for officers
    officer_ward = officer_user.officer_profile.ward_id
    if source.ward_id and source.ward_id != officer_ward and candidate.ward_id and candidate.ward_id != officer_ward:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Complaint outside officer ward")

    # Default primary is the earlier complaint (candidate) unless specified
    if primary_complaint_id is not None:
        if primary_complaint_id not in (source.id, candidate.id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="primary_complaint_id must be one of the two suggested complaints",
            )
        primary = source if primary_complaint_id == source.id else candidate
        secondary = candidate if primary_complaint_id == source.id else source
    else:
        primary, secondary = (candidate, source) if candidate.created_at <= source.created_at else (source, candidate)

    if secondary.merged_into_id is not None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Secondary complaint is already merged")

    # Mark secondary as merged into primary without deleting original submissions/evidence
    secondary.merged_into_id = primary.id
    suggestion.status = DuplicateStatus.CONFIRMED
    suggestion.reviewed_by_user_id = officer_user.id
    suggestion.reviewed_at = utc_now()

    merge = ComplaintMerge(
        primary_complaint_id=primary.id,
        merged_complaint_id=secondary.id,
        merged_by_officer_id=officer_user.officer_profile.id,
        merge_reason=merge_reason or "Officer confirmed duplicate complaint",
    )
    db.add(merge)

    db.add(
        ComplaintStatusHistory(
            complaint_id=secondary.id,
            from_status=secondary.status,
            to_status=secondary.status,
            changed_by_user_id=officer_user.id,
            remarks=f"Merged into primary complaint {primary.reference_code}",
            is_internal=False,
        )
    )
    db.add(
        ComplaintStatusHistory(
            complaint_id=primary.id,
            from_status=primary.status,
            to_status=primary.status,
            changed_by_user_id=officer_user.id,
            remarks=f"Linked duplicate complaint {secondary.reference_code} merged into this case",
            is_internal=False,
        )
    )

    record_audit_log(
        db,
        actor_user_id=officer_user.id,
        action="duplicate_merge_confirmed",
        entity_type="complaint_merge",
        entity_id=str(secondary.id),
        new_values={
            "primary_complaint_id": str(primary.id),
            "merged_complaint_id": str(secondary.id),
            "suggestion_id": str(suggestion.id),
        },
    )

    db.commit()
    db.refresh(merge)
    return merge


def reject_duplicate_suggestion(
    db: Session,
    *,
    suggestion_id: uuid.UUID,
    officer_user: User,
    reason: str | None = None,
) -> DuplicateSuggestion:
    """Reject a duplicate suggestion without merging."""
    if not officer_user.officer_profile:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Officer profile required")

    suggestion = (
        db.query(DuplicateSuggestion)
        .filter(DuplicateSuggestion.id == suggestion_id)
        .first()
    )
    if not suggestion:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Duplicate suggestion not found")
    if suggestion.status != DuplicateStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Duplicate suggestion already {suggestion.status.value}",
        )

    suggestion.status = DuplicateStatus.REJECTED
    suggestion.reviewed_by_user_id = officer_user.id
    suggestion.reviewed_at = utc_now()

    record_audit_log(
        db,
        actor_user_id=officer_user.id,
        action="duplicate_suggestion_rejected",
        entity_type="duplicate_suggestion",
        entity_id=str(suggestion.id),
        new_values={"reason": reason or "Officer determined complaints are distinct"},
    )
    db.commit()
    db.refresh(suggestion)
    return suggestion

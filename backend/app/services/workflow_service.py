from pathlib import Path
import uuid
from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.base import utc_now
from app.models import (
    Complaint,
    ComplaintStatusHistory,
    ResolutionEvidence,
    User,
)
from app.models.enums import ComplaintStatus, NotificationEventType, VerificationStatus
from app.services.audit_service import record_audit_log
from app.services.notification_service import notify_complaint_stakeholders
from app.services.storage_service import StorageService

RESOLUTION_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".pdf"}
RESOLUTION_MIMES = {"image/jpeg", "image/png", "image/webp", "application/pdf"}

# Validated lifecycle transitions (Resolved is intentionally excluded here:
# it can ONLY be reached via verify_resolution_evidence).
ALLOWED_TRANSITIONS: dict[ComplaintStatus, set[ComplaintStatus]] = {
    ComplaintStatus.SUBMITTED: {
        ComplaintStatus.UNDER_REVIEW,
        ComplaintStatus.ASSIGNED,
        ComplaintStatus.ON_HOLD,
        ComplaintStatus.REJECTED,
    },
    ComplaintStatus.UNDER_REVIEW: {
        ComplaintStatus.ASSIGNED,
        ComplaintStatus.ON_HOLD,
        ComplaintStatus.REJECTED,
    },
    ComplaintStatus.ASSIGNED: {
        ComplaintStatus.IN_PROGRESS,
        ComplaintStatus.ON_HOLD,
        ComplaintStatus.REJECTED,
    },
    ComplaintStatus.IN_PROGRESS: {
        ComplaintStatus.RESOLUTION_SUBMITTED,
        ComplaintStatus.AWAITING_VERIFICATION,
        ComplaintStatus.ON_HOLD,
    },
    ComplaintStatus.RESOLUTION_SUBMITTED: {
        ComplaintStatus.AWAITING_VERIFICATION,
        ComplaintStatus.IN_PROGRESS,
    },
    ComplaintStatus.AWAITING_VERIFICATION: {
        ComplaintStatus.IN_PROGRESS,
    },
    ComplaintStatus.ON_HOLD: {
        ComplaintStatus.UNDER_REVIEW,
        ComplaintStatus.ASSIGNED,
        ComplaintStatus.IN_PROGRESS,
        ComplaintStatus.REJECTED,
    },
    ComplaintStatus.REOPENED: {
        ComplaintStatus.UNDER_REVIEW,
        ComplaintStatus.ASSIGNED,
        ComplaintStatus.IN_PROGRESS,
    },
    ComplaintStatus.RESOLVED: set(),
    ComplaintStatus.REJECTED: set(),
}


def transition_complaint_status(
    db: Session,
    *,
    complaint: Complaint,
    to_status: ComplaintStatus,
    actor_user: User,
    remarks: str,
    is_internal: bool = False,
) -> Complaint:
    """Validate and execute a complaint status transition."""
    if to_status == ComplaintStatus.RESOLVED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Complaints cannot be marked Resolved directly; resolution evidence and officer verification are required.",
        )

    allowed = ALLOWED_TRANSITIONS.get(complaint.status, set())
    if to_status not in allowed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status transition from '{complaint.status.value}' to '{to_status.value}'.",
        )

    old_status = complaint.status
    complaint.status = to_status

    db.add(
        ComplaintStatusHistory(
            complaint_id=complaint.id,
            from_status=old_status,
            to_status=to_status,
            changed_by_user_id=actor_user.id,
            remarks=remarks.strip(),
            is_internal=is_internal,
        )
    )
    record_audit_log(
        db,
        actor_user_id=actor_user.id,
        action="complaint_status_changed",
        entity_type="complaint",
        entity_id=str(complaint.id),
        old_values={"status": old_status.value},
        new_values={"status": to_status.value, "is_internal": is_internal},
    )
    if not is_internal:
        notify_complaint_stakeholders(
            db,
            complaint=complaint,
            event_type=NotificationEventType.STATUS_CHANGED,
            title=f"Status Update: {complaint.reference_code}",
            message_text=(
                f"Complaint {complaint.reference_code} status changed from {old_status.value} "
                f"to {to_status.value}."
            ),
        )
    db.commit()
    db.refresh(complaint)
    return complaint


async def submit_resolution_evidence(
    db: Session,
    *,
    complaint: Complaint,
    actor_user: User,
    description: str,
    evidence_file: UploadFile,
) -> ResolutionEvidence:
    """Upload resolution evidence and advance complaint to Awaiting Verification."""
    if complaint.status not in (
        ComplaintStatus.ASSIGNED,
        ComplaintStatus.IN_PROGRESS,
        ComplaintStatus.REOPENED,
        ComplaintStatus.RESOLUTION_SUBMITTED,
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot submit resolution evidence while complaint is '{complaint.status.value}'.",
        )

    clean_desc = description.strip()
    if len(clean_desc) < 5:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Resolution description must be at least 5 characters.",
        )

    settings = get_settings()
    filename = evidence_file.filename or ""
    ext = Path(filename).suffix.lower()
    mime = (evidence_file.content_type or "").lower()
    if ext not in RESOLUTION_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported resolution evidence format '{ext}'. Allowed: {sorted(RESOLUTION_EXTENSIONS)}",
        )
    if mime and mime not in RESOLUTION_MIMES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Unsupported MIME type '{mime}'.")

    data = await evidence_file.read()
    if not data:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Resolution evidence file is empty.")
    if len(data) > settings.max_upload_size_mb * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"Resolution evidence exceeds {settings.max_upload_size_mb} MB limit.",
        )

    storage = StorageService()
    file_key, file_url, _ = storage.save_bytes(data, "resolution", ext)

    ev = ResolutionEvidence(
        complaint_id=complaint.id,
        submitted_by_user_id=actor_user.id,
        description=clean_desc,
        file_url=file_url,
        file_key=file_key,
        mime_type=mime or "application/octet-stream",
        verification_status=VerificationStatus.PENDING,
    )
    db.add(ev)

    old_status = complaint.status
    complaint.status = ComplaintStatus.AWAITING_VERIFICATION

    db.add(
        ComplaintStatusHistory(
            complaint_id=complaint.id,
            from_status=old_status,
            to_status=ComplaintStatus.RESOLUTION_SUBMITTED,
            changed_by_user_id=actor_user.id,
            remarks=f"Resolution evidence uploaded: {clean_desc}",
            is_internal=False,
        )
    )
    db.add(
        ComplaintStatusHistory(
            complaint_id=complaint.id,
            from_status=ComplaintStatus.RESOLUTION_SUBMITTED,
            to_status=ComplaintStatus.AWAITING_VERIFICATION,
            changed_by_user_id=actor_user.id,
            remarks="Awaiting officer verification before closure",
            is_internal=False,
        )
    )

    record_audit_log(
        db,
        actor_user_id=actor_user.id,
        action="resolution_evidence_submitted",
        entity_type="complaint",
        entity_id=str(complaint.id),
        new_values={"file_url": file_url},
    )
    notify_complaint_stakeholders(
        db,
        complaint=complaint,
        event_type=NotificationEventType.RESOLUTION_SUBMITTED,
        title=f"Resolution Submitted: {complaint.reference_code}",
        message_text=(
            f"Resolution evidence has been submitted for complaint {complaint.reference_code} "
            f"and is now awaiting officer verification."
        ),
    )
    db.commit()
    db.refresh(ev)
    return ev


def verify_resolution_and_close(
    db: Session,
    *,
    complaint: Complaint,
    officer_user: User,
    approve: bool,
    resolution_evidence_id: uuid.UUID | None = None,
    rejection_reason: str | None = None,
    remarks: str | None = None,
) -> Complaint:
    """Approve or reject submitted resolution evidence; only approval closes to Resolved."""
    if complaint.status not in (
        ComplaintStatus.RESOLUTION_SUBMITTED,
        ComplaintStatus.AWAITING_VERIFICATION,
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Complaint must be awaiting verification to verify resolution (current: '{complaint.status.value}').",
        )

    query = db.query(ResolutionEvidence).filter(ResolutionEvidence.complaint_id == complaint.id)
    if resolution_evidence_id:
        query = query.filter(ResolutionEvidence.id == resolution_evidence_id)
    ev = query.order_by(ResolutionEvidence.created_at.desc()).first()

    if not ev:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No resolution evidence found; cannot verify or close complaint.",
        )

    now = utc_now()
    old_status = complaint.status

    if approve:
        ev.verification_status = VerificationStatus.APPROVED
        ev.verified_by_user_id = officer_user.id
        ev.verified_at = now
        complaint.status = ComplaintStatus.RESOLVED
        complaint.resolved_at = now

        db.add(
            ComplaintStatusHistory(
                complaint_id=complaint.id,
                from_status=old_status,
                to_status=ComplaintStatus.RESOLVED,
                changed_by_user_id=officer_user.id,
                remarks=(remarks or "Resolution evidence verified and complaint closed.").strip(),
                is_internal=False,
            )
        )
        record_audit_log(
            db,
            actor_user_id=officer_user.id,
            action="resolution_verified_closed",
            entity_type="complaint",
            entity_id=str(complaint.id),
            old_values={"status": old_status.value},
            new_values={"status": ComplaintStatus.RESOLVED.value, "evidence_id": str(ev.id)},
        )
        notify_complaint_stakeholders(
            db,
            complaint=complaint,
            event_type=NotificationEventType.COMPLAINT_RESOLVED,
            title=f"Complaint Resolved: {complaint.reference_code}",
            message_text=(
                f"Complaint {complaint.reference_code} has been verified and marked Resolved. "
                f"You can now view the resolution evidence."
            ),
        )
    else:
        if not rejection_reason or len(rejection_reason.strip()) < 3:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="rejection_reason is required when rejecting resolution evidence.",
            )
        ev.verification_status = VerificationStatus.REJECTED
        ev.verified_by_user_id = officer_user.id
        ev.verified_at = now
        ev.rejection_reason = rejection_reason.strip()
        complaint.status = ComplaintStatus.IN_PROGRESS

        db.add(
            ComplaintStatusHistory(
                complaint_id=complaint.id,
                from_status=old_status,
                to_status=ComplaintStatus.IN_PROGRESS,
                changed_by_user_id=officer_user.id,
                remarks=f"Resolution evidence rejected: {rejection_reason.strip()}",
                is_internal=False,
            )
        )
        record_audit_log(
            db,
            actor_user_id=officer_user.id,
            action="resolution_evidence_rejected",
            entity_type="complaint",
            entity_id=str(complaint.id),
            old_values={"status": old_status.value},
            new_values={"status": ComplaintStatus.IN_PROGRESS.value, "rejection_reason": ev.rejection_reason},
        )

    db.commit()
    db.refresh(complaint)
    return complaint


def reopen_complaint_workflow(
    db: Session,
    *,
    complaint: Complaint,
    citizen_user: User,
    reason: str,
) -> Complaint:
    """Allow a citizen to reopen their own Resolved or Rejected complaint."""
    cid = citizen_user.citizen_profile.id if citizen_user.citizen_profile else None
    if complaint.primary_citizen_id != cid:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the reporting citizen can reopen this complaint.",
        )
    if complaint.status not in (ComplaintStatus.RESOLVED, ComplaintStatus.REJECTED):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Only Resolved or Rejected complaints can be reopened (current: '{complaint.status.value}').",
        )

    old_status = complaint.status
    complaint.status = ComplaintStatus.REOPENED
    complaint.resolved_at = None

    db.add(
        ComplaintStatusHistory(
            complaint_id=complaint.id,
            from_status=old_status,
            to_status=ComplaintStatus.REOPENED,
            changed_by_user_id=citizen_user.id,
            remarks=f"Citizen requested review/reopen: {reason.strip()}",
            is_internal=False,
        )
    )
    record_audit_log(
        db,
        actor_user_id=citizen_user.id,
        action="complaint_reopened",
        entity_type="complaint",
        entity_id=str(complaint.id),
        old_values={"status": old_status.value},
        new_values={"status": ComplaintStatus.REOPENED.value, "reason": reason.strip()},
    )
    db.commit()
    db.refresh(complaint)
    return complaint

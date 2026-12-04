from pathlib import Path
import uuid
from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import (
    Complaint,
    ComplaintCategory,
    ComplaintLocation,
    ComplaintStatusHistory,
    ComplaintSubmission,
    UploadedEvidence,
    User,
    Ward,
)
from app.models.enums import (
    ComplaintStatus,
    EvidenceType,
    LocationSource,
    PriorityLevel,
    SourceType,
)
from app.services.audit_service import record_audit_log
from app.services.storage_service import StorageService

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
IMAGE_MIME_TYPES = {"image/jpeg", "image/png", "image/webp"}

AUDIO_EXTENSIONS = {".wav", ".mp3", ".m4a"}
AUDIO_MIME_TYPES = {
    "audio/wav",
    "audio/x-wav",
    "audio/wave",
    "audio/mpeg",
    "audio/mp3",
    "audio/mp4",
    "audio/m4a",
    "audio/x-m4a",
}


async def _validate_and_read_upload(
    upload: UploadFile,
    allowed_extensions: set[str],
    allowed_mimes: set[str],
    label: str,
) -> tuple[bytes, str, str]:
    """Validate file extension, MIME type, and size; return (bytes, ext, mime)."""
    settings = get_settings()
    max_bytes = settings.max_upload_size_mb * 1024 * 1024

    filename = upload.filename or ""
    ext = Path(filename).suffix.lower()
    mime = (upload.content_type or "").lower()

    if ext not in allowed_extensions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported {label} extension '{ext}'. Allowed: {sorted(allowed_extensions)}",
        )
    if mime and mime not in allowed_mimes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported {label} MIME type '{mime}'.",
        )

    data = await upload.read()
    if not data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Uploaded {label} file is empty.",
        )
    if len(data) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"{label.capitalize()} file exceeds {settings.max_upload_size_mb} MB limit.",
        )
    return data, ext, mime or "application/octet-stream"


def _generate_reference_code(db: Session) -> str:
    count = db.query(Complaint).count()
    return f"CR-2026-{count + 1:04d}-{uuid.uuid4().hex[:4].upper()}"


async def create_multimodal_complaint(
    db: Session,
    *,
    current_user: User,
    title: str | None,
    description: str | None,
    category_slug: str | None,
    ward_id: uuid.UUID | None,
    address_text: str | None,
    landmark: str | None,
    latitude: float | None,
    longitude: float | None,
    language: str,
    images: list[UploadFile] | None,
    audio: UploadFile | None,
    ip_address: str | None = None,
) -> Complaint:
    """Validate multimodal inputs, persist evidence, and create an immutable submission."""
    if not current_user.citizen_profile:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only citizen accounts can submit complaints",
        )

    clean_desc = (description or "").strip()
    valid_images = [img for img in (images or []) if img.filename]
    has_audio = bool(audio and audio.filename)

    if not clean_desc and not valid_images and not has_audio:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide a complaint description, at least one image, or a voice recording.",
        )

    modalities = int(bool(clean_desc)) + int(bool(valid_images)) + int(has_audio)
    if modalities > 1:
        source_type = SourceType.MULTIMODAL
    elif has_audio:
        source_type = SourceType.VOICE
    elif valid_images:
        source_type = SourceType.IMAGE
    else:
        source_type = SourceType.TEXT

    # Validate category or default to other-civic
    category = None
    if category_slug:
        category = (
            db.query(ComplaintCategory)
            .filter(ComplaintCategory.slug == category_slug, ComplaintCategory.is_active.is_(True))
            .first()
        )
    if not category:
        category = (
            db.query(ComplaintCategory)
            .filter(ComplaintCategory.slug == "other-civic")
            .first()
        ) or db.query(ComplaintCategory).first()
    if not category:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Complaint categories are not initialized",
        )

    # Validate ward if provided
    resolved_ward_id = ward_id or current_user.citizen_profile.ward_id
    if resolved_ward_id:
        ward = db.query(Ward).filter(Ward.id == resolved_ward_id).first()
        if not ward:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ward not found")

    # Validate and read all uploads before creating DB rows
    storage = StorageService()
    prepared_files: list[tuple[bytes, str, str, str, EvidenceType]] = []

    for img in valid_images:
        data, ext, mime = await _validate_and_read_upload(
            img, IMAGE_EXTENSIONS, IMAGE_MIME_TYPES, "image"
        )
        prepared_files.append((data, ext, mime, img.filename or "image", EvidenceType.IMAGE))

    if has_audio and audio is not None:
        data, ext, mime = await _validate_and_read_upload(
            audio, AUDIO_EXTENSIONS, AUDIO_MIME_TYPES, "audio"
        )
        prepared_files.append((data, ext, mime, audio.filename or "audio", EvidenceType.AUDIO))

    resolved_title = (title or "").strip()
    if not resolved_title:
        if clean_desc:
            resolved_title = clean_desc[:100] + ("..." if len(clean_desc) > 100 else "")
        elif has_audio:
            resolved_title = "Voice grievance submission (pending AI transcription)"
        else:
            resolved_title = "Photographic grievance submission (pending AI review)"

    resolved_desc = clean_desc or "Submitted via media upload; awaiting AI extraction."

    complaint = Complaint(
        reference_code=_generate_reference_code(db),
        title=resolved_title,
        description=resolved_desc,
        category_id=category.id,
        priority=category.default_priority or PriorityLevel.MEDIUM,
        status=ComplaintStatus.SUBMITTED,
        ward_id=resolved_ward_id,
        primary_citizen_id=current_user.citizen_profile.id,
        officer_verified=False,
    )
    db.add(complaint)
    db.flush()

    submission = ComplaintSubmission(
        complaint_id=complaint.id,
        citizen_id=current_user.citizen_profile.id,
        source_type=source_type,
        raw_text=clean_desc or None,
        detected_language=language,
    )
    db.add(submission)
    db.flush()

    for data, ext, mime, orig_name, ev_type in prepared_files:
        subdir = "evidence/images" if ev_type == EvidenceType.IMAGE else "evidence/audio"
        file_key, file_url, checksum = storage.save_bytes(data, subdir, ext)
        db.add(
            UploadedEvidence(
                submission_id=submission.id,
                complaint_id=complaint.id,
                file_url=file_url,
                file_key=file_key,
                original_filename=orig_name[:255],
                mime_type=mime,
                file_size_bytes=len(data),
                evidence_type=ev_type,
                checksum_sha256=checksum,
            )
        )

    if any(v is not None for v in (address_text, landmark, latitude, longitude)):
        db.add(
            ComplaintLocation(
                complaint_id=complaint.id,
                address_text=address_text.strip() if address_text else None,
                landmark=landmark.strip() if landmark else None,
                latitude=latitude,
                longitude=longitude,
                location_source=LocationSource.USER_PIN,
                is_verified=False,
            )
        )

    db.add(
        ComplaintStatusHistory(
            complaint_id=complaint.id,
            from_status=None,
            to_status=ComplaintStatus.SUBMITTED,
            changed_by_user_id=current_user.id,
            remarks="Complaint submitted by citizen",
            is_internal=False,
        )
    )

    record_audit_log(
        db,
        actor_user_id=current_user.id,
        action="complaint_submitted",
        entity_type="complaint",
        entity_id=str(complaint.id),
        new_values={
            "reference_code": complaint.reference_code,
            "source_type": source_type.value,
            "evidence_count": len(prepared_files),
        },
        ip_address=ip_address,
    )

    db.commit()
    db.refresh(complaint)
    return complaint

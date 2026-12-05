import uuid
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile, status
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.core.rate_limit import limiter
from app.core.security import get_current_user, require_roles
from app.db.session import get_db
from app.models import Complaint, ComplaintCategory, ComplaintLocation, ComplaintSubmission, User
from app.models.enums import ComplaintStatus, PriorityLevel, RoleName
from app.schemas.complaint import (
    CategoryOut,
    ComplaintDetailOut,
    ComplaintSummaryOut,
    MapMarkerOut,
)
from app.schemas.workflow import ReopenComplaintRequest
from app.services.intake_service import create_multimodal_complaint
from app.services.workflow_service import reopen_complaint_workflow

router = APIRouter(prefix="/complaints", tags=["complaints"])


@router.get("/categories", response_model=list[CategoryOut])
def list_categories(db: Session = Depends(get_db)) -> list[CategoryOut]:
    """List active complaint categories."""
    cats = (
        db.query(ComplaintCategory)
        .filter(ComplaintCategory.is_active.is_(True))
        .order_by(ComplaintCategory.name.asc())
        .all()
    )
    return [CategoryOut.model_validate(c) for c in cats]


@router.get("/map", response_model=list[MapMarkerOut])
def get_map_markers(
    category_id: uuid.UUID | None = Query(default=None),
    ward_id: uuid.UUID | None = Query(default=None),
    status_filter: ComplaintStatus | None = Query(default=None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[MapMarkerOut]:
    """Return geo-located complaint markers without exposing citizen PII."""
    query = (
        db.query(Complaint)
        .join(ComplaintLocation, ComplaintLocation.complaint_id == Complaint.id)
        .options(joinedload(Complaint.location))
        .filter(
            ComplaintLocation.latitude.is_not(None),
            ComplaintLocation.longitude.is_not(None),
            Complaint.merged_into_id.is_(None),
        )
    )
    if category_id:
        query = query.filter(Complaint.category_id == category_id)
    if ward_id:
        query = query.filter(Complaint.ward_id == ward_id)
    if status_filter:
        query = query.filter(Complaint.status == status_filter)

    complaints = query.order_by(Complaint.created_at.desc()).limit(200).all()
    return [
        MapMarkerOut(
            id=c.id,
            reference_code=c.reference_code,
            title=c.title,
            category_id=c.category_id,
            status=c.status,
            priority=c.priority,
            latitude=c.location.latitude,
            longitude=c.location.longitude,
            landmark=c.location.landmark,
            ward_id=c.ward_id,
            created_at=c.created_at,
        )
        for c in complaints
        if c.location and c.location.latitude is not None and c.location.longitude is not None
    ]


@router.post("", response_model=ComplaintDetailOut, status_code=status.HTTP_201_CREATED)
@limiter.limit("15/minute")
async def submit_complaint(
    request: Request,
    title: str | None = Form(default=None),
    description: str | None = Form(default=None),
    category_slug: str | None = Form(default=None),
    ward_id: uuid.UUID | None = Form(default=None),
    address_text: str | None = Form(default=None),
    landmark: str | None = Form(default=None),
    latitude: float | None = Form(default=None),
    longitude: float | None = Form(default=None),
    language: str = Form(default="en"),
    images: list[UploadFile] | None = File(default=None),
    audio: UploadFile | None = File(default=None),
    current_user: User = Depends(require_roles(RoleName.CITIZEN)),
    db: Session = Depends(get_db),
) -> ComplaintDetailOut:
    """Citizen-only multimodal complaint submission endpoint."""
    complaint = await create_multimodal_complaint(
        db,
        current_user=current_user,
        title=title,
        description=description,
        category_slug=category_slug,
        ward_id=ward_id,
        address_text=address_text,
        landmark=landmark,
        latitude=latitude,
        longitude=longitude,
        language=language,
        images=images,
        audio=audio,
        ip_address=request.client.host if request.client else None,
    )
    return _load_complaint_detail(db, complaint.id, hide_internal=True)


@router.get("", response_model=list[ComplaintSummaryOut])
def list_complaints(
    status_filter: ComplaintStatus | None = Query(default=None, alias="status"),
    priority: PriorityLevel | None = Query(default=None),
    category_id: uuid.UUID | None = Query(default=None),
    ward_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ComplaintSummaryOut]:
    """List complaints scoped strictly by user role."""
    query = db.query(Complaint).options(joinedload(Complaint.location))

    role = current_user.role.name
    if role == RoleName.CITIZEN:
        if not current_user.citizen_profile:
            return []
        cid = current_user.citizen_profile.id
        query = query.filter(
            or_(
                Complaint.primary_citizen_id == cid,
                Complaint.submissions.any(ComplaintSubmission.citizen_id == cid),
            )
        )
    elif role == RoleName.OFFICER:
        if not current_user.officer_profile:
            return []
        query = query.filter(Complaint.ward_id == current_user.officer_profile.ward_id)
    elif role == RoleName.STAFF:
        if not current_user.staff_profile:
            return []
        query = query.filter(Complaint.department_id == current_user.staff_profile.department_id)
    elif role == RoleName.ADMIN:
        if ward_id:
            query = query.filter(Complaint.ward_id == ward_id)

    if status_filter:
        query = query.filter(Complaint.status == status_filter)
    if priority:
        query = query.filter(Complaint.priority == priority)
    if category_id:
        query = query.filter(Complaint.category_id == category_id)

    complaints = query.order_by(Complaint.created_at.desc()).all()
    return [ComplaintSummaryOut.model_validate(c) for c in complaints]


@router.get("/{complaint_id}", response_model=ComplaintDetailOut)
def get_complaint_detail(
    complaint_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ComplaintDetailOut:
    """Return complaint details with strict ownership and ward-level authorization."""
    complaint = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not complaint:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found")

    role = current_user.role.name
    hide_internal = False

    if role == RoleName.CITIZEN:
        cid = current_user.citizen_profile.id if current_user.citizen_profile else None
        is_owner = complaint.primary_citizen_id == cid or any(
            s.citizen_id == cid for s in complaint.submissions
        )
        if not is_owner:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only access your own complaints",
            )
        hide_internal = True
    elif role == RoleName.OFFICER:
        if (
            not current_user.officer_profile
            or complaint.ward_id != current_user.officer_profile.ward_id
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Officers can only access complaints in their assigned ward",
            )
    elif role == RoleName.STAFF:
        if (
            not current_user.staff_profile
            or complaint.department_id != current_user.staff_profile.department_id
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Department staff can only access complaints assigned to their department",
            )

    return _load_complaint_detail(db, complaint.id, hide_internal=hide_internal)


@router.post("/{complaint_id}/reopen", response_model=ComplaintDetailOut)
def reopen_complaint(
    complaint_id: uuid.UUID,
    payload: ReopenComplaintRequest,
    current_user: User = Depends(require_roles(RoleName.CITIZEN)),
    db: Session = Depends(get_db),
) -> ComplaintDetailOut:
    """Allow the reporting citizen to reopen a Resolved or Rejected complaint."""
    complaint = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not complaint:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found")
    reopen_complaint_workflow(
        db,
        complaint=complaint,
        citizen_user=current_user,
        reason=payload.reason,
    )
    return _load_complaint_detail(db, complaint.id, hide_internal=True)


def _load_complaint_detail(
    db: Session, complaint_id: uuid.UUID, *, hide_internal: bool
) -> ComplaintDetailOut:
    complaint = (
        db.query(Complaint)
        .options(
            joinedload(Complaint.location),
            joinedload(Complaint.submissions),
            joinedload(Complaint.evidence),
            joinedload(Complaint.status_history),
            joinedload(Complaint.resolution_evidence),
        )
        .filter(Complaint.id == complaint_id)
        .first()
    )
    detail = ComplaintDetailOut.model_validate(complaint)
    if hide_internal:
        detail.status_history = [h for h in detail.status_history if not h.is_internal]
    return detail

import uuid
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session, joinedload

from app.api.v1.complaints import _load_complaint_detail
from app.core.security import require_roles
from app.db.session import get_db
from app.models import (
    Complaint,
    ComplaintAssignment,
    ComplaintCategory,
    ComplaintLocation,
    ComplaintStatusHistory,
    Department,
    Officer,
    User,
    Ward,
)
from app.models.enums import AssignmentType, ComplaintStatus, LocationSource, NotificationEventType, RoleName
from app.schemas.complaint import ComplaintDetailOut, DepartmentOut
from app.schemas.notification import RequestInfoPayload
from app.schemas.officer import (
    AssignmentHistoryOut,
    AssignComplaintRequest,
    OfficerReviewRequest,
)
from app.schemas.workflow import StatusTransitionRequest, VerifyResolutionRequest
from app.services.audit_service import record_audit_log
from app.services.notification_service import notify_complaint_stakeholders
from app.services.workflow_service import (
    submit_resolution_evidence,
    transition_complaint_status,
    verify_resolution_and_close,
)

router = APIRouter(prefix="/officer", tags=["officer-workflows"])


def _get_ward_scoped_complaint(db: Session, complaint_id: uuid.UUID, current_user: User) -> Complaint:
    complaint = (
        db.query(Complaint)
        .options(joinedload(Complaint.location))
        .filter(Complaint.id == complaint_id)
        .first()
    )
    if not complaint:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found")

    if current_user.role.name == RoleName.OFFICER:
        if not current_user.officer_profile or (
            complaint.ward_id is not None and complaint.ward_id != current_user.officer_profile.ward_id
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Complaint is outside your assigned ward",
            )
    return complaint


@router.get("/departments", response_model=list[DepartmentOut])
def list_active_departments(
    current_user: User = Depends(require_roles(RoleName.OFFICER, RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> list[DepartmentOut]:
    """List active municipal departments for assignment."""
    depts = db.query(Department).filter(Department.is_active.is_(True)).order_by(Department.name.asc()).all()
    return [DepartmentOut.model_validate(d) for d in depts]


@router.patch("/complaints/{complaint_id}/review", response_model=ComplaintDetailOut)
def review_and_verify_complaint(
    complaint_id: uuid.UUID,
    payload: OfficerReviewRequest,
    current_user: User = Depends(require_roles(RoleName.OFFICER, RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> ComplaintDetailOut:
    """Edit/verify AI-extracted fields and location details for a complaint."""
    complaint = _get_ward_scoped_complaint(db, complaint_id, current_user)
    old_values = {
        "title": complaint.title,
        "category_id": str(complaint.category_id),
        "priority": complaint.priority.value,
        "ward_id": str(complaint.ward_id) if complaint.ward_id else None,
        "officer_verified": complaint.officer_verified,
    }

    if payload.title is not None:
        complaint.title = payload.title.strip()
    if payload.description is not None:
        complaint.description = payload.description.strip()
    if payload.category_id is not None:
        cat = db.query(ComplaintCategory).filter(ComplaintCategory.id == payload.category_id).first()
        if not cat:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")
        complaint.category_id = cat.id
    if payload.priority is not None:
        complaint.priority = payload.priority
    if payload.ward_id is not None:
        ward = db.query(Ward).filter(Ward.id == payload.ward_id).first()
        if not ward:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ward not found")
        complaint.ward_id = ward.id

    complaint.officer_verified = payload.officer_verified

    if any(v is not None for v in (payload.address_text, payload.landmark, payload.latitude, payload.longitude)):
        loc = complaint.location
        if loc is None:
            loc = ComplaintLocation(
                complaint_id=complaint.id,
                location_source=LocationSource.OFFICER_CORRECTED,
                is_verified=True,
            )
            db.add(loc)
        if payload.address_text is not None:
            loc.address_text = payload.address_text.strip()
        if payload.landmark is not None:
            loc.landmark = payload.landmark.strip()
        if payload.latitude is not None:
            loc.latitude = payload.latitude
        if payload.longitude is not None:
            loc.longitude = payload.longitude
        loc.location_source = LocationSource.OFFICER_CORRECTED
        loc.is_verified = True

    if complaint.status == ComplaintStatus.SUBMITTED:
        complaint.status = ComplaintStatus.UNDER_REVIEW
        db.add(
            ComplaintStatusHistory(
                complaint_id=complaint.id,
                from_status=ComplaintStatus.SUBMITTED,
                to_status=ComplaintStatus.UNDER_REVIEW,
                changed_by_user_id=current_user.id,
                remarks="Officer reviewed AI-extracted details",
                is_internal=False,
            )
        )

    record_audit_log(
        db,
        actor_user_id=current_user.id,
        action="officer_reviewed_complaint",
        entity_type="complaint",
        entity_id=str(complaint.id),
        old_values=old_values,
        new_values={
            "title": complaint.title,
            "category_id": str(complaint.category_id),
            "priority": complaint.priority.value,
            "officer_verified": complaint.officer_verified,
        },
    )
    db.commit()
    return _load_complaint_detail(db, complaint.id, hide_internal=False)


@router.post("/complaints/{complaint_id}/assign", response_model=ComplaintDetailOut)
def assign_or_reassign_complaint(
    complaint_id: uuid.UUID,
    payload: AssignComplaintRequest,
    current_user: User = Depends(require_roles(RoleName.OFFICER, RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> ComplaintDetailOut:
    """Confirm suggested department or manually reassign complaint with full history."""
    complaint = _get_ward_scoped_complaint(db, complaint_id, current_user)

    dept = db.query(Department).filter(Department.id == payload.department_id, Department.is_active.is_(True)).first()
    if not dept:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Active department not found")

    if payload.assigned_officer_id is not None:
        off = db.query(Officer).filter(Officer.id == payload.assigned_officer_id).first()
        if not off:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assigned officer not found")

    is_reassignment = complaint.department_id is not None and complaint.department_id != dept.id
    if not is_reassignment and complaint.suggested_department_id and complaint.suggested_department_id == dept.id:
        assignment_type = AssignmentType.OFFICER_CONFIRMED
    else:
        assignment_type = AssignmentType.MANUAL_REASSIGNMENT

    old_dept_id = str(complaint.department_id) if complaint.department_id else None
    complaint.department_id = dept.id
    complaint.assigned_officer_id = payload.assigned_officer_id or (
        current_user.officer_profile.id if current_user.officer_profile else complaint.assigned_officer_id
    )
    if payload.staff_name is not None:
        complaint.assigned_staff_name = payload.staff_name.strip()

    db.add(
        ComplaintAssignment(
            complaint_id=complaint.id,
            department_id=dept.id,
            assigned_officer_id=complaint.assigned_officer_id,
            staff_name=complaint.assigned_staff_name,
            assigned_by_user_id=current_user.id,
            assignment_type=assignment_type,
            reason=payload.reason.strip(),
        )
    )

    if complaint.status in (ComplaintStatus.SUBMITTED, ComplaintStatus.UNDER_REVIEW):
        prev_status = complaint.status
        complaint.status = ComplaintStatus.ASSIGNED
        db.add(
            ComplaintStatusHistory(
                complaint_id=complaint.id,
                from_status=prev_status,
                to_status=ComplaintStatus.ASSIGNED,
                changed_by_user_id=current_user.id,
                remarks=f"Assigned to {dept.name}: {payload.reason.strip()}",
                is_internal=False,
            )
        )
    else:
        db.add(
            ComplaintStatusHistory(
                complaint_id=complaint.id,
                from_status=complaint.status,
                to_status=complaint.status,
                changed_by_user_id=current_user.id,
                remarks=f"Department updated to {dept.name}: {payload.reason.strip()}",
                is_internal=False,
            )
        )

    record_audit_log(
        db,
        actor_user_id=current_user.id,
        action="complaint_assigned",
        entity_type="complaint",
        entity_id=str(complaint.id),
        old_values={"department_id": old_dept_id},
        new_values={
            "department_id": str(dept.id),
            "assignment_type": assignment_type.value,
            "reason": payload.reason.strip(),
        },
    )
    notify_complaint_stakeholders(
        db,
        complaint=complaint,
        event_type=(
            NotificationEventType.DEPARTMENT_CHANGED
            if is_reassignment
            else NotificationEventType.COMPLAINT_ASSIGNED
        ),
        title=(
            f"Department Changed: {complaint.reference_code}"
            if is_reassignment
            else f"Complaint Assigned: {complaint.reference_code}"
        ),
        message_text=(
            f"Complaint {complaint.reference_code} has been "
            f"{'reassigned' if is_reassignment else 'assigned'} to {dept.name}."
        ),
    )
    db.commit()
    return _load_complaint_detail(db, complaint.id, hide_internal=False)


@router.get("/complaints/{complaint_id}/assignments", response_model=list[AssignmentHistoryOut])
def get_assignment_history(
    complaint_id: uuid.UUID,
    current_user: User = Depends(require_roles(RoleName.OFFICER, RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> list[AssignmentHistoryOut]:
    """Return full assignment and reassignment history for a complaint."""
    _get_ward_scoped_complaint(db, complaint_id, current_user)
    rows = (
        db.query(ComplaintAssignment)
        .filter(ComplaintAssignment.complaint_id == complaint_id)
        .order_by(ComplaintAssignment.created_at.asc())
        .all()
    )
    return [AssignmentHistoryOut.model_validate(r) for r in rows]


@router.post("/complaints/{complaint_id}/status", response_model=ComplaintDetailOut)
def update_complaint_status(
    complaint_id: uuid.UUID,
    payload: StatusTransitionRequest,
    current_user: User = Depends(require_roles(RoleName.OFFICER, RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> ComplaintDetailOut:
    """Validate and perform a complaint status transition (blocks direct closure to Resolved)."""
    complaint = _get_ward_scoped_complaint(db, complaint_id, current_user)
    transition_complaint_status(
        db,
        complaint=complaint,
        to_status=payload.to_status,
        actor_user=current_user,
        remarks=payload.remarks,
        is_internal=payload.is_internal,
    )
    return _load_complaint_detail(db, complaint.id, hide_internal=False)


@router.post("/complaints/{complaint_id}/resolution-evidence", response_model=ComplaintDetailOut)
async def upload_resolution_evidence(
    complaint_id: uuid.UUID,
    description: str = Form(...),
    evidence_file: UploadFile = File(...),
    current_user: User = Depends(require_roles(RoleName.OFFICER, RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> ComplaintDetailOut:
    """Upload resolution evidence photograph/document and advance to Awaiting Verification."""
    complaint = _get_ward_scoped_complaint(db, complaint_id, current_user)
    await submit_resolution_evidence(
        db,
        complaint=complaint,
        actor_user=current_user,
        description=description,
        evidence_file=evidence_file,
    )
    return _load_complaint_detail(db, complaint.id, hide_internal=False)


@router.post("/complaints/{complaint_id}/verify-resolution", response_model=ComplaintDetailOut)
def verify_resolution(
    complaint_id: uuid.UUID,
    payload: VerifyResolutionRequest,
    current_user: User = Depends(require_roles(RoleName.OFFICER, RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> ComplaintDetailOut:
    """Officer verification gate: approve (close to Resolved) or reject resolution evidence."""
    complaint = _get_ward_scoped_complaint(db, complaint_id, current_user)
    verify_resolution_and_close(
        db,
        complaint=complaint,
        officer_user=current_user,
        approve=payload.approve,
        resolution_evidence_id=payload.resolution_evidence_id,
        rejection_reason=payload.rejection_reason,
        remarks=payload.remarks,
    )
    return _load_complaint_detail(db, complaint.id, hide_internal=False)


@router.post("/complaints/{complaint_id}/request-info", response_model=ComplaintDetailOut)
def request_additional_info(
    complaint_id: uuid.UUID,
    payload: RequestInfoPayload,
    current_user: User = Depends(require_roles(RoleName.OFFICER, RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> ComplaintDetailOut:
    """Request additional details from affected citizens and send notification."""
    complaint = _get_ward_scoped_complaint(db, complaint_id, current_user)
    db.add(
        ComplaintStatusHistory(
            complaint_id=complaint.id,
            from_status=complaint.status,
            to_status=complaint.status,
            changed_by_user_id=current_user.id,
            remarks=f"Additional information requested: {payload.message.strip()}",
            is_internal=False,
        )
    )
    notify_complaint_stakeholders(
        db,
        complaint=complaint,
        event_type=NotificationEventType.INFO_REQUESTED,
        title=f"Information Requested: {complaint.reference_code}",
        message_text=(
            f"Officer requested additional information for {complaint.reference_code}: "
            f"{payload.message.strip()}"
        ),
    )
    record_audit_log(
        db,
        actor_user_id=current_user.id,
        action="officer_requested_info",
        entity_type="complaint",
        entity_id=str(complaint.id),
        new_values={"message": payload.message.strip()},
    )
    db.commit()
    return _load_complaint_detail(db, complaint.id, hide_internal=False)

import uuid
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session, joinedload

from app.api.v1.complaints import _load_complaint_detail
from app.core.security import require_roles
from app.db.session import get_db
from app.models import Complaint, User
from app.models.enums import ComplaintStatus, RoleName
from app.schemas.complaint import ComplaintDetailOut
from app.schemas.workflow import StatusTransitionRequest
from app.services.workflow_service import submit_resolution_evidence, transition_complaint_status

router = APIRouter(prefix="/staff", tags=["department-staff"])


def _get_department_scoped_complaint(db: Session, complaint_id: uuid.UUID, current_user: User) -> Complaint:
    complaint = (
        db.query(Complaint)
        .options(joinedload(Complaint.location))
        .filter(Complaint.id == complaint_id)
        .first()
    )
    if not complaint:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found")

    if current_user.role.name == RoleName.STAFF:
        if not current_user.staff_profile or complaint.department_id != current_user.staff_profile.department_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Complaint is not assigned to your department",
            )
    return complaint


@router.post("/complaints/{complaint_id}/start-work", response_model=ComplaintDetailOut)
def start_work_on_complaint(
    complaint_id: uuid.UUID,
    payload: StatusTransitionRequest = StatusTransitionRequest(
        to_status=ComplaintStatus.IN_PROGRESS,
        remarks="Department field staff started work on site",
    ),
    current_user: User = Depends(require_roles(RoleName.STAFF, RoleName.OFFICER, RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> ComplaintDetailOut:
    """Allow department staff to move an Assigned/Reopened complaint to In Progress."""
    complaint = _get_department_scoped_complaint(db, complaint_id, current_user)
    if payload.to_status not in (ComplaintStatus.IN_PROGRESS, ComplaintStatus.ON_HOLD):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Department staff can only transition status to In Progress or On Hold.",
        )
    transition_complaint_status(
        db,
        complaint=complaint,
        to_status=payload.to_status,
        actor_user=current_user,
        remarks=payload.remarks,
        is_internal=False,
    )
    return _load_complaint_detail(db, complaint.id, hide_internal=False)


@router.post("/complaints/{complaint_id}/resolution-evidence", response_model=ComplaintDetailOut)
async def submit_verification_request(
    complaint_id: uuid.UUID,
    description: str = Form(...),
    evidence_file: UploadFile = File(...),
    current_user: User = Depends(require_roles(RoleName.STAFF, RoleName.OFFICER, RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> ComplaintDetailOut:
    """Department staff submits resolution evidence and sends verification request to Ward Officer."""
    complaint = _get_department_scoped_complaint(db, complaint_id, current_user)
    await submit_resolution_evidence(
        db,
        complaint=complaint,
        actor_user=current_user,
        description=description,
        evidence_file=evidence_file,
    )
    return _load_complaint_detail(db, complaint.id, hide_internal=False)

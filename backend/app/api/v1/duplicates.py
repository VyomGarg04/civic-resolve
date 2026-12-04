import uuid
from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.core.security import require_roles
from app.db.session import get_db
from app.models import Complaint, DuplicateSuggestion, User
from app.models.enums import DuplicateStatus, RoleName
from app.schemas.duplicate import (
    ConfirmMergeRequest,
    DuplicateSuggestionOut,
    MergeRecordOut,
    RejectDuplicateRequest,
)
from app.services.duplicate_service import (
    confirm_duplicate_merge,
    reject_duplicate_suggestion,
)

router = APIRouter(prefix="/officer/duplicates", tags=["officer-duplicates"])


@router.get("", response_model=list[DuplicateSuggestionOut])
def list_duplicate_suggestions(
    status_filter: DuplicateStatus | None = Query(default=DuplicateStatus.PENDING, alias="status"),
    current_user: User = Depends(require_roles(RoleName.OFFICER, RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> list[DuplicateSuggestionOut]:
    """List duplicate suggestions for the officer's ward (or all for admin)."""
    query = db.query(DuplicateSuggestion).options(
        joinedload(DuplicateSuggestion.source_complaint).joinedload(Complaint.location),
        joinedload(DuplicateSuggestion.source_complaint).joinedload(Complaint.submissions),
        joinedload(DuplicateSuggestion.source_complaint).joinedload(Complaint.evidence),
        joinedload(DuplicateSuggestion.candidate_complaint).joinedload(Complaint.location),
        joinedload(DuplicateSuggestion.candidate_complaint).joinedload(Complaint.submissions),
        joinedload(DuplicateSuggestion.candidate_complaint).joinedload(Complaint.evidence),
    )

    if status_filter is not None:
        query = query.filter(DuplicateSuggestion.status == status_filter)

    if current_user.role.name == RoleName.OFFICER and current_user.officer_profile:
        ward_id = current_user.officer_profile.ward_id
        query = query.filter(
            or_(
                DuplicateSuggestion.source_complaint.has(Complaint.ward_id == ward_id),
                DuplicateSuggestion.candidate_complaint.has(Complaint.ward_id == ward_id),
            )
        )

    suggestions = query.order_by(DuplicateSuggestion.similarity_score.desc()).all()
    return [DuplicateSuggestionOut.model_validate(s) for s in suggestions]


@router.post("/{suggestion_id}/confirm", response_model=MergeRecordOut)
def confirm_duplicate(
    suggestion_id: uuid.UUID,
    payload: ConfirmMergeRequest = ConfirmMergeRequest(),
    current_user: User = Depends(require_roles(RoleName.OFFICER, RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> MergeRecordOut:
    """Officer-confirmed merge of duplicate complaints."""
    merge = confirm_duplicate_merge(
        db,
        suggestion_id=suggestion_id,
        officer_user=current_user,
        primary_complaint_id=payload.primary_complaint_id,
        merge_reason=payload.merge_reason,
    )
    return MergeRecordOut.model_validate(merge)


@router.post("/{suggestion_id}/reject", response_model=DuplicateSuggestionOut)
def reject_duplicate(
    suggestion_id: uuid.UUID,
    payload: RejectDuplicateRequest = RejectDuplicateRequest(),
    current_user: User = Depends(require_roles(RoleName.OFFICER, RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> DuplicateSuggestionOut:
    """Reject a duplicate suggestion without merging."""
    suggestion = reject_duplicate_suggestion(
        db,
        suggestion_id=suggestion_id,
        officer_user=current_user,
        reason=payload.reason,
    )
    return DuplicateSuggestionOut.model_validate(suggestion)

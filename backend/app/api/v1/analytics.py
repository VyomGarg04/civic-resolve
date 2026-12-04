from collections import Counter, defaultdict
from datetime import datetime
import uuid
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.security import require_roles
from app.db.session import get_db
from app.models import (
    Complaint,
    ComplaintCategory,
    Department,
    DuplicateSuggestion,
    Ward,
)
from app.models.enums import ComplaintStatus, DuplicateStatus, PriorityLevel, RoleName
from app.models.identity import User

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/citizen")
def get_citizen_analytics(
    current_user: User = Depends(require_roles(RoleName.CITIZEN)),
    db: Session = Depends(get_db),
) -> dict:
    """Return personal complaint statistics for the logged-in citizen."""
    cid = current_user.citizen_profile.id if current_user.citizen_profile else None
    if not cid:
        return {"total": 0, "active": 0, "resolved": 0, "by_status": {}}

    complaints = (
        db.query(Complaint)
        .filter(Complaint.primary_citizen_id == cid)
        .order_by(Complaint.updated_at.desc())
        .all()
    )
    total = len(complaints)
    resolved = sum(1 for c in complaints if c.status == ComplaintStatus.RESOLVED)
    active = sum(
        1 for c in complaints if c.status not in (ComplaintStatus.RESOLVED, ComplaintStatus.REJECTED)
    )
    by_status = dict(Counter(c.status.value for c in complaints))
    return {
        "total": total,
        "active": active,
        "resolved": resolved,
        "by_status": by_status,
    }


@router.get("/officer")
def get_officer_analytics(
    current_user: User = Depends(require_roles(RoleName.OFFICER, RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    """Return ward-scoped triage metrics and distributions for officers."""
    query = db.query(Complaint).filter(Complaint.merged_into_id.is_(None))
    ward_id = (
        current_user.officer_profile.ward_id
        if current_user.role.name == RoleName.OFFICER and current_user.officer_profile
        else None
    )
    if ward_id:
        query = query.filter(Complaint.ward_id == ward_id)

    complaints = query.all()
    cat_names = {c.id: c.name for c in db.query(ComplaintCategory).all()}
    dept_names = {d.id: d.name for d in db.query(Department).all()}
    ward_names = {w.id: w.name for w in db.query(Ward).all()}

    dup_query = db.query(DuplicateSuggestion).filter(DuplicateSuggestion.status == DuplicateStatus.PENDING)
    if ward_id:
        dup_query = dup_query.filter(
            DuplicateSuggestion.source_complaint.has(Complaint.ward_id == ward_id)
        )

    by_category = Counter(cat_names.get(c.category_id, "Unknown") for c in complaints)
    by_priority = Counter(c.priority.value for c in complaints)
    by_department = Counter(
        dept_names.get(c.department_id, "Unassigned") if c.department_id else "Unassigned"
        for c in complaints
    )
    by_ward = Counter(ward_names.get(c.ward_id, "Unassigned") if c.ward_id else "Unassigned" for c in complaints)

    return {
        "total_received": len(complaints),
        "pending_count": sum(
            1 for c in complaints if c.status not in (ComplaintStatus.RESOLVED, ComplaintStatus.REJECTED)
        ),
        "unassigned_count": sum(1 for c in complaints if c.department_id is None),
        "pending_duplicates": dup_query.count(),
        "awaiting_verification": sum(
            1
            for c in complaints
            if c.status in (ComplaintStatus.RESOLUTION_SUBMITTED, ComplaintStatus.AWAITING_VERIFICATION)
        ),
        "by_category": [{"name": k, "count": v} for k, v in by_category.items()],
        "by_priority": [{"name": k, "count": v} for k, v in by_priority.items()],
        "by_department": [{"name": k, "count": v} for k, v in by_department.items()],
        "by_ward": [{"name": k, "count": v} for k, v in by_ward.items()],
    }


@router.get("/admin")
def get_admin_analytics(
    ward_id: uuid.UUID | None = Query(default=None),
    department_id: uuid.UUID | None = Query(default=None),
    category_id: uuid.UUID | None = Query(default=None),
    status_filter: ComplaintStatus | None = Query(default=None, alias="status"),
    priority: PriorityLevel | None = Query(default=None),
    date_from: datetime | None = Query(default=None),
    date_to: datetime | None = Query(default=None),
    _: User = Depends(require_roles(RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    """Return system-wide filtered analytics for administrators."""
    query = db.query(Complaint).filter(Complaint.merged_into_id.is_(None))
    if ward_id:
        query = query.filter(Complaint.ward_id == ward_id)
    if department_id:
        query = query.filter(Complaint.department_id == department_id)
    if category_id:
        query = query.filter(Complaint.category_id == category_id)
    if status_filter:
        query = query.filter(Complaint.status == status_filter)
    if priority:
        query = query.filter(Complaint.priority == priority)
    if date_from:
        query = query.filter(Complaint.created_at >= date_from)
    if date_to:
        query = query.filter(Complaint.created_at <= date_to)

    complaints = query.all()
    cat_names = {c.id: c.name for c in db.query(ComplaintCategory).all()}
    dept_names = {d.id: d.name for d in db.query(Department).all()}
    ward_names = {w.id: w.name for w in db.query(Ward).all()}

    resolved_count = sum(1 for c in complaints if c.status == ComplaintStatus.RESOLVED)
    reopened_count = sum(1 for c in complaints if c.status == ComplaintStatus.REOPENED)
    pending_verif = sum(
        1
        for c in complaints
        if c.status in (ComplaintStatus.RESOLUTION_SUBMITTED, ComplaintStatus.AWAITING_VERIFICATION)
    )
    open_count = sum(
        1 for c in complaints if c.status not in (ComplaintStatus.RESOLVED, ComplaintStatus.REJECTED)
    )

    by_ward = Counter(ward_names.get(c.ward_id, "Unassigned") if c.ward_id else "Unassigned" for c in complaints)
    by_category = Counter(cat_names.get(c.category_id, "Unknown") for c in complaints)

    dept_perf: dict[str, dict[str, int]] = defaultdict(lambda: {"total": 0, "resolved": 0, "open": 0})
    for c in complaints:
        d_name = dept_names.get(c.department_id, "Unassigned") if c.department_id else "Unassigned"
        dept_perf[d_name]["total"] += 1
        if c.status == ComplaintStatus.RESOLVED:
            dept_perf[d_name]["resolved"] += 1
        elif c.status != ComplaintStatus.REJECTED:
            dept_perf[d_name]["open"] += 1

    trend_map: dict[str, int] = defaultdict(int)
    for c in complaints:
        day_key = c.created_at.strftime("%Y-%m-%d")
        trend_map[day_key] += 1

    return {
        "total_volume": len(complaints),
        "open_cases": open_count,
        "resolved_cases": resolved_count,
        "reopened_cases": reopened_count,
        "pending_verification": pending_verif,
        "by_ward": [{"name": k, "count": v} for k, v in by_ward.items()],
        "by_category": [{"name": k, "count": v} for k, v in by_category.items()],
        "department_performance": [
            {"name": k, **v} for k, v in dept_perf.items()
        ],
        "trends": [
            {"date": k, "count": trend_map[k]} for k in sorted(trend_map.keys())
        ],
    }

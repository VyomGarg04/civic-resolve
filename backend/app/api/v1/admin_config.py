import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.security import require_roles
from app.db.session import get_db
from app.models import (
    AuditLog,
    ComplaintCategory,
    Department,
    RoutingRule,
    UrgencyRule,
    User,
    Ward,
)
from app.models.enums import RoleName
from app.schemas.auth import WardSummary
from app.schemas.complaint import CategoryOut, DepartmentOut
from app.schemas.officer import (
    AuditLogOut,
    CategoryCreateUpdate,
    DepartmentCreateUpdate,
    RoutingRuleCreateUpdate,
    RoutingRuleOut,
    UrgencyRuleCreateUpdate,
    UrgencyRuleOut,
    WardCreateUpdate,
)
from app.services.audit_service import record_audit_log

router = APIRouter(prefix="/admin", tags=["admin-configuration"])


# --- Wards ---
@router.get("/wards", response_model=list[WardSummary])
def list_wards(
    _: User = Depends(require_roles(RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> list[WardSummary]:
    return [WardSummary.model_validate(w) for w in db.query(Ward).order_by(Ward.code.asc()).all()]


@router.post("/wards", response_model=WardSummary, status_code=status.HTTP_201_CREATED)
def create_ward(
    payload: WardCreateUpdate,
    admin: User = Depends(require_roles(RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> WardSummary:
    if db.query(Ward).filter((Ward.code == payload.code) | (Ward.name == payload.name)).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Ward code or name already exists")
    ward = Ward(**payload.model_dump())
    db.add(ward)
    db.flush()
    record_audit_log(db, actor_user_id=admin.id, action="admin_created_ward", entity_type="ward", entity_id=str(ward.id), new_values=payload.model_dump())
    db.commit()
    db.refresh(ward)
    return WardSummary.model_validate(ward)


# --- Departments ---
@router.get("/departments", response_model=list[DepartmentOut])
def list_departments(
    _: User = Depends(require_roles(RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> list[DepartmentOut]:
    return [DepartmentOut.model_validate(d) for d in db.query(Department).order_by(Department.code.asc()).all()]


@router.post("/departments", response_model=DepartmentOut, status_code=status.HTTP_201_CREATED)
def create_department(
    payload: DepartmentCreateUpdate,
    admin: User = Depends(require_roles(RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> DepartmentOut:
    if db.query(Department).filter((Department.code == payload.code) | (Department.name == payload.name)).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Department code or name already exists")
    dept = Department(**payload.model_dump())
    db.add(dept)
    db.flush()
    record_audit_log(db, actor_user_id=admin.id, action="admin_created_department", entity_type="department", entity_id=str(dept.id), new_values=payload.model_dump())
    db.commit()
    db.refresh(dept)
    return DepartmentOut.model_validate(dept)


# --- Categories ---
@router.post("/categories", response_model=CategoryOut, status_code=status.HTTP_201_CREATED)
def create_category(
    payload: CategoryCreateUpdate,
    admin: User = Depends(require_roles(RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> CategoryOut:
    if db.query(ComplaintCategory).filter(ComplaintCategory.slug == payload.slug).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Category slug already exists")
    cat = ComplaintCategory(**payload.model_dump())
    db.add(cat)
    db.flush()
    record_audit_log(db, actor_user_id=admin.id, action="admin_created_category", entity_type="category", entity_id=str(cat.id), new_values={"slug": cat.slug})
    db.commit()
    db.refresh(cat)
    return CategoryOut.model_validate(cat)


# --- Routing Rules ---
@router.get("/routing-rules", response_model=list[RoutingRuleOut])
def list_routing_rules(
    _: User = Depends(require_roles(RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> list[RoutingRuleOut]:
    rules = db.query(RoutingRule).order_by(RoutingRule.rule_priority.desc()).all()
    return [RoutingRuleOut.model_validate(r) for r in rules]


@router.post("/routing-rules", response_model=RoutingRuleOut, status_code=status.HTTP_201_CREATED)
def create_routing_rule(
    payload: RoutingRuleCreateUpdate,
    admin: User = Depends(require_roles(RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> RoutingRuleOut:
    existing = (
        db.query(RoutingRule)
        .filter(RoutingRule.category_id == payload.category_id, RoutingRule.ward_id == payload.ward_id)
        .first()
    )
    if existing:
        existing.department_id = payload.department_id
        existing.priority_override = payload.priority_override
        existing.rule_priority = payload.rule_priority
        existing.is_active = payload.is_active
        rule = existing
    else:
        rule = RoutingRule(**payload.model_dump())
        db.add(rule)
    db.flush()
    record_audit_log(
        db,
        actor_user_id=admin.id,
        action="admin_upserted_routing_rule",
        entity_type="routing_rule",
        entity_id=str(rule.id),
        new_values={"category_id": str(payload.category_id), "department_id": str(payload.department_id)},
    )
    db.commit()
    db.refresh(rule)
    return RoutingRuleOut.model_validate(rule)


@router.delete("/routing-rules/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_routing_rule(
    rule_id: uuid.UUID,
    admin: User = Depends(require_roles(RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> None:
    rule = db.query(RoutingRule).filter(RoutingRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Routing rule not found")
    db.delete(rule)
    record_audit_log(db, actor_user_id=admin.id, action="admin_deleted_routing_rule", entity_type="routing_rule", entity_id=str(rule_id))
    db.commit()


# --- Urgency Rules ---
@router.get("/urgency-rules", response_model=list[UrgencyRuleOut])
def list_urgency_rules(
    _: User = Depends(require_roles(RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> list[UrgencyRuleOut]:
    return [UrgencyRuleOut.model_validate(u) for u in db.query(UrgencyRule).all()]


@router.post("/urgency-rules", response_model=UrgencyRuleOut, status_code=status.HTTP_201_CREATED)
def create_urgency_rule(
    payload: UrgencyRuleCreateUpdate,
    admin: User = Depends(require_roles(RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> UrgencyRuleOut:
    if db.query(UrgencyRule).filter(UrgencyRule.name == payload.name).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Urgency rule name already exists")
    u_rule = UrgencyRule(**payload.model_dump())
    db.add(u_rule)
    db.flush()
    record_audit_log(db, actor_user_id=admin.id, action="admin_created_urgency_rule", entity_type="urgency_rule", entity_id=str(u_rule.id), new_values={"name": u_rule.name})
    db.commit()
    db.refresh(u_rule)
    return UrgencyRuleOut.model_validate(u_rule)


# --- Audit Logs ---
@router.get("/audit-logs", response_model=list[AuditLogOut])
def list_audit_logs(
    limit: int = Query(default=100, ge=1, le=500),
    entity_type: str | None = Query(default=None),
    _: User = Depends(require_roles(RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> list[AuditLogOut]:
    query = db.query(AuditLog)
    if entity_type:
        query = query.filter(AuditLog.entity_type == entity_type)
    logs = query.order_by(AuditLog.created_at.desc()).limit(limit).all()
    return [AuditLogOut.model_validate(log) for log in logs]

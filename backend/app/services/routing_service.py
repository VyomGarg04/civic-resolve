from sqlalchemy.orm import Session

from app.models import (
    Complaint,
    ComplaintAssignment,
    RoutingRule,
    UrgencyRule,
)
from app.models.enums import AssignmentType, PriorityLevel

_PRIORITY_RANK = {
    PriorityLevel.LOW: 1,
    PriorityLevel.MEDIUM: 2,
    PriorityLevel.HIGH: 3,
    PriorityLevel.CRITICAL: 4,
}


def evaluate_routing_and_urgency(db: Session, complaint: Complaint) -> RoutingRule | None:
    """Evaluate DB routing rules and urgency rules for a newly submitted complaint.

    Sets `suggested_department_id`, escalates `priority` if urgency rules match,
    and records an `auto_suggested` assignment entry.
    """
    # 1. Urgency rules evaluation
    text_blob = f"{complaint.title} {complaint.description}".lower()
    urgency_rules = (
        db.query(UrgencyRule)
        .filter(
            UrgencyRule.is_active.is_(True),
            (UrgencyRule.category_id == complaint.category_id) | (UrgencyRule.category_id.is_(None)),
        )
        .all()
    )
    for u_rule in urgency_rules:
        if any(kw.lower() in text_blob for kw in (u_rule.keywords or [])):
            if _PRIORITY_RANK[u_rule.resulting_priority] > _PRIORITY_RANK[complaint.priority]:
                complaint.priority = u_rule.resulting_priority

    # 2. Routing rule lookup (ward-specific override first, then global category rule)
    rule = None
    if complaint.ward_id is not None:
        rule = (
            db.query(RoutingRule)
            .filter(
                RoutingRule.is_active.is_(True),
                RoutingRule.category_id == complaint.category_id,
                RoutingRule.ward_id == complaint.ward_id,
            )
            .order_by(RoutingRule.rule_priority.desc())
            .first()
        )
    if rule is None:
        rule = (
            db.query(RoutingRule)
            .filter(
                RoutingRule.is_active.is_(True),
                RoutingRule.category_id == complaint.category_id,
                RoutingRule.ward_id.is_(None),
            )
            .order_by(RoutingRule.rule_priority.desc())
            .first()
        )

    if rule is None:
        return None

    complaint.suggested_department_id = rule.department_id
    if rule.priority_override and _PRIORITY_RANK[rule.priority_override] > _PRIORITY_RANK[complaint.priority]:
        complaint.priority = rule.priority_override

    db.add(
        ComplaintAssignment(
            complaint_id=complaint.id,
            department_id=rule.department_id,
            assigned_officer_id=None,
            assigned_by_user_id=None,
            assignment_type=AssignmentType.AUTO_SUGGESTED,
            reason="Auto-suggested by configurable database routing rule",
        )
    )
    return rule

import uuid
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import AssignmentType, PriorityLevel


class OfficerReviewRequest(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=255)
    description: str | None = Field(default=None, min_length=3, max_length=4000)
    category_id: uuid.UUID | None = None
    priority: PriorityLevel | None = None
    ward_id: uuid.UUID | None = None
    address_text: str | None = None
    landmark: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    officer_verified: bool = True


class AssignComplaintRequest(BaseModel):
    department_id: uuid.UUID
    assigned_officer_id: uuid.UUID | None = None
    staff_name: str | None = Field(default=None, max_length=150)
    reason: str = Field(default="Officer department assignment", min_length=3, max_length=500)


class AssignmentHistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    complaint_id: uuid.UUID
    department_id: uuid.UUID
    assigned_officer_id: uuid.UUID | None = None
    staff_name: str | None = None
    assigned_by_user_id: uuid.UUID | None = None
    assignment_type: AssignmentType
    reason: str | None = None
    created_at: datetime


class WardCreateUpdate(BaseModel):
    code: str = Field(..., min_length=2, max_length=32)
    name: str = Field(..., min_length=2, max_length=120)
    description: str | None = None
    center_lat: float | None = None
    center_lng: float | None = None


class DepartmentCreateUpdate(BaseModel):
    code: str = Field(..., min_length=2, max_length=32)
    name: str = Field(..., min_length=2, max_length=150)
    description: str | None = None
    sla_hours: int = Field(default=48, ge=1, le=720)
    is_active: bool = True


class CategoryCreateUpdate(BaseModel):
    slug: str = Field(..., min_length=2, max_length=64)
    name: str = Field(..., min_length=2, max_length=150)
    description: str | None = None
    default_priority: PriorityLevel = PriorityLevel.MEDIUM
    is_active: bool = True


class RoutingRuleCreateUpdate(BaseModel):
    category_id: uuid.UUID
    ward_id: uuid.UUID | None = None
    department_id: uuid.UUID
    priority_override: PriorityLevel | None = None
    rule_priority: int = 100
    is_active: bool = True


class RoutingRuleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    category_id: uuid.UUID
    ward_id: uuid.UUID | None = None
    department_id: uuid.UUID
    priority_override: PriorityLevel | None = None
    rule_priority: int
    is_active: bool


class UrgencyRuleCreateUpdate(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    keywords: list[str] = Field(default_factory=list)
    category_id: uuid.UUID | None = None
    resulting_priority: PriorityLevel = PriorityLevel.HIGH
    is_active: bool = True


class UrgencyRuleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    keywords: list[str]
    category_id: uuid.UUID | None = None
    resulting_priority: PriorityLevel
    is_active: bool


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    actor_user_id: uuid.UUID | None = None
    action: str
    entity_type: str
    entity_id: str
    old_values: dict | None = None
    new_values: dict | None = None
    ip_address: str | None = None
    created_at: datetime

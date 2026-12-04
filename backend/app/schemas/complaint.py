import uuid
from datetime import datetime
from typing import Any
from pydantic import BaseModel, ConfigDict

from app.models.enums import (
    ComplaintStatus,
    EvidenceType,
    LocationSource,
    PriorityLevel,
    SourceType,
    VerificationStatus,
)


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    slug: str
    name: str
    description: str | None = None
    default_priority: PriorityLevel


class DepartmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    code: str
    name: str
    sla_hours: int


class LocationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    address_text: str | None = None
    landmark: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    location_source: LocationSource
    is_verified: bool


class EvidenceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    submission_id: uuid.UUID
    file_url: str
    original_filename: str
    mime_type: str
    file_size_bytes: int
    evidence_type: EvidenceType
    ai_visual_notes: str | None = None
    created_at: datetime


class SubmissionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    citizen_id: uuid.UUID
    source_type: SourceType
    raw_text: str | None = None
    original_transcript: str | None = None
    detected_language: str
    submitted_at: datetime


class StatusHistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    from_status: ComplaintStatus | None = None
    to_status: ComplaintStatus
    remarks: str | None = None
    is_internal: bool
    created_at: datetime


class ResolutionEvidenceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    description: str
    file_url: str
    mime_type: str
    verification_status: VerificationStatus
    rejection_reason: str | None = None
    verified_at: datetime | None = None
    created_at: datetime


class ComplaintSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    reference_code: str
    title: str
    description: str
    status: ComplaintStatus
    priority: PriorityLevel
    category_id: uuid.UUID
    ward_id: uuid.UUID | None = None
    department_id: uuid.UUID | None = None
    suggested_department_id: uuid.UUID | None = None
    officer_verified: bool
    merged_into_id: uuid.UUID | None = None
    created_at: datetime
    updated_at: datetime
    location: LocationOut | None = None


class ComplaintDetailOut(ComplaintSummaryOut):
    ai_extracted_data: dict[str, Any] | None = None
    ai_confidence: float | None = None
    assigned_staff_name: str | None = None
    resolved_at: datetime | None = None
    submissions: list[SubmissionOut] = []
    evidence: list[EvidenceOut] = []
    status_history: list[StatusHistoryOut] = []
    resolution_evidence: list[ResolutionEvidenceOut] = []


class MapMarkerOut(BaseModel):
    id: uuid.UUID
    reference_code: str
    title: str
    category_id: uuid.UUID
    status: ComplaintStatus
    priority: PriorityLevel
    latitude: float
    longitude: float
    landmark: str | None = None
    ward_id: uuid.UUID | None = None
    created_at: datetime

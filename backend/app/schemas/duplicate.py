import uuid
from datetime import datetime
from pydantic import BaseModel, ConfigDict

from app.models.enums import DuplicateStatus
from app.schemas.complaint import ComplaintDetailOut


class DuplicateSuggestionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    source_complaint_id: uuid.UUID
    candidate_complaint_id: uuid.UUID
    similarity_score: float
    distance_meters: float | None = None
    match_reasons: list[str]
    status: DuplicateStatus
    reviewed_at: datetime | None = None
    created_at: datetime
    source_complaint: ComplaintDetailOut
    candidate_complaint: ComplaintDetailOut


class ConfirmMergeRequest(BaseModel):
    primary_complaint_id: uuid.UUID | None = None
    merge_reason: str | None = None


class RejectDuplicateRequest(BaseModel):
    reason: str | None = None


class MergeRecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    primary_complaint_id: uuid.UUID
    merged_complaint_id: uuid.UUID
    merged_by_officer_id: uuid.UUID
    merge_reason: str | None = None
    merged_at: datetime

import uuid
from pydantic import BaseModel, Field

from app.models.enums import ComplaintStatus


class StatusTransitionRequest(BaseModel):
    to_status: ComplaintStatus
    remarks: str = Field(..., min_length=3, max_length=1000)
    is_internal: bool = False


class VerifyResolutionRequest(BaseModel):
    resolution_evidence_id: uuid.UUID | None = None
    approve: bool
    rejection_reason: str | None = Field(default=None, max_length=1000)
    remarks: str | None = Field(default=None, max_length=1000)


class ReopenComplaintRequest(BaseModel):
    reason: str = Field(..., min_length=5, max_length=1000)

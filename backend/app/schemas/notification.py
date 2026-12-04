import uuid
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import NotificationEventType


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    complaint_id: uuid.UUID | None = None
    event_type: NotificationEventType
    title: str
    message_text: str
    audio_url: str | None = None
    language: str
    is_read: bool
    created_at: datetime


class RequestInfoPayload(BaseModel):
    message: str = Field(..., min_length=5, max_length=1000)

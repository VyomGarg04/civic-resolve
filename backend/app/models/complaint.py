import uuid
from datetime import datetime
from typing import Any
from sqlalchemy import Boolean, DateTime, Enum, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, utc_now
from app.models.enums import (
    ComplaintStatus,
    EvidenceType,
    LocationSource,
    PriorityLevel,
    SourceType,
)

JSONType = JSON().with_variant(JSONB(), "postgresql")


class Complaint(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Canonical civic complaint record."""

    __tablename__ = "complaints"

    reference_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    category_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("complaint_categories.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    priority: Mapped[PriorityLevel] = mapped_column(
        Enum(PriorityLevel, name="priority_level_enum", native_enum=False),
        default=PriorityLevel.MEDIUM,
        nullable=False,
        index=True,
    )
    status: Mapped[ComplaintStatus] = mapped_column(
        Enum(ComplaintStatus, name="complaint_status_enum", native_enum=False),
        default=ComplaintStatus.SUBMITTED,
        nullable=False,
        index=True,
    )
    ward_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("wards.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    department_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("departments.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    suggested_department_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("departments.id", ondelete="SET NULL"),
        nullable=True,
    )
    assigned_officer_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("officers.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    assigned_staff_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    primary_citizen_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("citizens.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    ai_extracted_data: Mapped[dict[str, Any] | None] = mapped_column(JSONType, nullable=True)
    ai_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    officer_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    merged_into_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("complaints.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    category = relationship("ComplaintCategory", back_populates="complaints")
    ward = relationship("Ward", back_populates="complaints")
    department = relationship("Department", foreign_keys=[department_id], back_populates="complaints")
    suggested_department = relationship("Department", foreign_keys=[suggested_department_id])
    assigned_officer = relationship("Officer", foreign_keys=[assigned_officer_id])
    primary_citizen = relationship("Citizen", foreign_keys=[primary_citizen_id])
    merged_into = relationship("Complaint", remote_side="Complaint.id", foreign_keys=[merged_into_id])

    submissions: Mapped[list["ComplaintSubmission"]] = relationship(
        "ComplaintSubmission", back_populates="complaint", cascade="all, delete-orphan"
    )
    evidence: Mapped[list["UploadedEvidence"]] = relationship(
        "UploadedEvidence", back_populates="complaint", cascade="all, delete-orphan"
    )
    location: Mapped["ComplaintLocation | None"] = relationship(
        "ComplaintLocation", back_populates="complaint", uselist=False, cascade="all, delete-orphan"
    )
    assignments = relationship("ComplaintAssignment", back_populates="complaint", cascade="all, delete-orphan")
    status_history = relationship(
        "ComplaintStatusHistory", back_populates="complaint", cascade="all, delete-orphan"
    )
    resolution_evidence = relationship(
        "ResolutionEvidence", back_populates="complaint", cascade="all, delete-orphan"
    )


class ComplaintSubmission(Base, UUIDPrimaryKeyMixin):
    """Immutable original citizen submission (preserved even after merging)."""

    __tablename__ = "complaint_submissions"

    complaint_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("complaints.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    citizen_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("citizens.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    source_type: Mapped[SourceType] = mapped_column(
        Enum(SourceType, name="source_type_enum", native_enum=False),
        nullable=False,
    )
    raw_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    original_transcript: Mapped[str | None] = mapped_column(Text, nullable=True)
    detected_language: Mapped[str] = mapped_column(String(16), default="en", nullable=False)
    ai_extraction_snapshot: Mapped[dict[str, Any] | None] = mapped_column(JSONType, nullable=True)
    embedding_vector: Mapped[list[float] | None] = mapped_column(JSONType, nullable=True)
    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    complaint: Mapped["Complaint"] = relationship("Complaint", back_populates="submissions")
    citizen = relationship("Citizen")
    evidence: Mapped[list["UploadedEvidence"]] = relationship(
        "UploadedEvidence", back_populates="submission", cascade="all, delete-orphan"
    )


class UploadedEvidence(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Uploaded image, audio, or document evidence linked to a submission & complaint."""

    __tablename__ = "uploaded_evidence"

    submission_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("complaint_submissions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    complaint_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("complaints.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    file_url: Mapped[str] = mapped_column(String(500), nullable=False)
    file_key: Mapped[str] = mapped_column(String(300), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    evidence_type: Mapped[EvidenceType] = mapped_column(
        Enum(EvidenceType, name="evidence_type_enum", native_enum=False),
        nullable=False,
    )
    ai_visual_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    checksum_sha256: Mapped[str] = mapped_column(String(64), nullable=False)

    submission: Mapped["ComplaintSubmission"] = relationship("ComplaintSubmission", back_populates="evidence")
    complaint: Mapped["Complaint"] = relationship("Complaint", back_populates="evidence")


class ComplaintLocation(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Structured geographic & landmark metadata for a complaint."""

    __tablename__ = "complaint_locations"

    complaint_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("complaints.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    address_text: Mapped[str | None] = mapped_column(String(300), nullable=True)
    landmark: Mapped[str | None] = mapped_column(String(200), nullable=True)
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    location_source: Mapped[LocationSource] = mapped_column(
        Enum(LocationSource, name="location_source_enum", native_enum=False),
        default=LocationSource.USER_PIN,
        nullable=False,
    )
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    complaint: Mapped["Complaint"] = relationship("Complaint", back_populates="location")

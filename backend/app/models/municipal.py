import uuid
from typing import Any
from sqlalchemy import Boolean, Enum, Float, ForeignKey, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.enums import PriorityLevel

JSONType = JSON().with_variant(JSONB(), "postgresql")


class Ward(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Municipal administrative ward."""

    __tablename__ = "wards"

    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    center_lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    center_lng: Mapped[float | None] = mapped_column(Float, nullable=True)
    boundary_geojson: Mapped[dict[str, Any] | None] = mapped_column(JSONType, nullable=True)

    citizens = relationship("Citizen", back_populates="ward")
    officers = relationship("Officer", back_populates="ward")
    complaints = relationship("Complaint", back_populates="ward")


class Department(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Municipal department responsible for resolving complaints."""

    __tablename__ = "departments"

    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(150), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    sla_hours: Mapped[int] = mapped_column(Integer, default=48, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    officers = relationship("Officer", back_populates="department")
    routing_rules = relationship("RoutingRule", back_populates="department")
    complaints = relationship("Complaint", foreign_keys="Complaint.department_id", back_populates="department")


class ComplaintCategory(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Predefined civic complaint category taxonomy."""

    __tablename__ = "complaint_categories"

    slug: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(150), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    default_priority: Mapped[PriorityLevel] = mapped_column(
        Enum(PriorityLevel, name="priority_level_enum", native_enum=False),
        default=PriorityLevel.MEDIUM,
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    routing_rules = relationship("RoutingRule", back_populates="category")
    complaints = relationship("Complaint", back_populates="category")


class RoutingRule(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Configurable category/ward -> department routing rule."""

    __tablename__ = "routing_rules"
    __table_args__ = (
        UniqueConstraint("category_id", "ward_id", name="uq_routing_category_ward"),
    )

    category_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("complaint_categories.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    ward_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("wards.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    department_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("departments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    priority_override: Mapped[PriorityLevel | None] = mapped_column(
        Enum(PriorityLevel, name="priority_level_enum", native_enum=False),
        nullable=True,
    )
    rule_priority: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    category = relationship("ComplaintCategory", back_populates="routing_rules")
    ward = relationship("Ward")
    department = relationship("Department", back_populates="routing_rules")


class UrgencyRule(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Configurable keyword/category rule for urgency escalation."""

    __tablename__ = "urgency_rules"

    name: Mapped[str] = mapped_column(String(150), unique=True, nullable=False)
    keywords: Mapped[list[str]] = mapped_column(JSONType, default=list, nullable=False)
    category_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("complaint_categories.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    resulting_priority: Mapped[PriorityLevel] = mapped_column(
        Enum(PriorityLevel, name="priority_level_enum", native_enum=False),
        default=PriorityLevel.HIGH,
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    category = relationship("ComplaintCategory")

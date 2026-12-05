import uuid
from sqlalchemy import Boolean, Enum, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.enums import RoleName


class Role(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """System role definition (citizen, officer, admin)."""

    __tablename__ = "roles"

    name: Mapped[RoleName] = mapped_column(
        Enum(RoleName, name="role_name_enum", native_enum=False),
        unique=True,
        nullable=False,
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    users: Mapped[list["User"]] = relationship("User", back_populates="role")


class User(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Authenticated user account."""

    __tablename__ = "users"

    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    preferred_language: Mapped[str] = mapped_column(String(10), default="en", nullable=False)
    role_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("roles.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    role: Mapped["Role"] = relationship("Role", back_populates="users")
    citizen_profile: Mapped["Citizen | None"] = relationship(
        "Citizen", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    officer_profile: Mapped["Officer | None"] = relationship(
        "Officer", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    staff_profile: Mapped["StaffMember | None"] = relationship(
        "StaffMember", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    admin_profile: Mapped["Administrator | None"] = relationship(
        "Administrator", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )


class Citizen(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Citizen profile linked 1:1 to a User."""

    __tablename__ = "citizens"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    ward_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("wards.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    address_summary: Mapped[str | None] = mapped_column(String(255), nullable=True)

    user: Mapped["User"] = relationship("User", back_populates="citizen_profile")
    ward = relationship("Ward", back_populates="citizens")


class Officer(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Ward or departmental municipal officer profile linked 1:1 to a User."""

    __tablename__ = "officers"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    ward_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("wards.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    department_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("departments.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    designation: Mapped[str] = mapped_column(String(120), default="Ward Grievance Officer", nullable=False)
    is_ward_officer: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    user: Mapped["User"] = relationship("User", back_populates="officer_profile")
    ward = relationship("Ward", back_populates="officers")
    department = relationship("Department", back_populates="officers")


class Administrator(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """System administrator profile linked 1:1 to a User."""

    __tablename__ = "administrators"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(120), default="Municipal System Administrator", nullable=False)

    user: Mapped["User"] = relationship("User", back_populates="admin_profile")


class StaffMember(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Department field staff who execute work and submit resolution verification requests."""

    __tablename__ = "staff_members"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    department_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("departments.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    ward_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("wards.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    designation: Mapped[str] = mapped_column(String(120), default="Field Engineer", nullable=False)

    user: Mapped["User"] = relationship("User", back_populates="staff_profile")
    department = relationship("Department")
    ward = relationship("Ward")

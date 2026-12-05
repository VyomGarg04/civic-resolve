"""add_staff_members

Revision ID: 0002_add_staff_members
Revises: 8f9362337e58
Create Date: 2026-12-05 15:38:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002_add_staff_members"
down_revision: Union[str, Sequence[str], None] = "8f9362337e58"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "staff_members",
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("department_id", sa.UUID(), nullable=False),
        sa.Column("ward_id", sa.UUID(), nullable=True),
        sa.Column("designation", sa.String(length=120), nullable=False),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["department_id"], ["departments.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["ward_id"], ["wards.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id"),
    )
    op.create_index(op.f("ix_staff_members_department_id"), "staff_members", ["department_id"], unique=False)
    op.create_index(op.f("ix_staff_members_ward_id"), "staff_members", ["ward_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_staff_members_ward_id"), table_name="staff_members")
    op.drop_index(op.f("ix_staff_members_department_id"), table_name="staff_members")
    op.drop_table("staff_members")

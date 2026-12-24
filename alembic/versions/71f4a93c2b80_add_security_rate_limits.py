"""Add persistent security rate limits.

Revision ID: 71f4a93c2b80
Revises: 5ad72112d5e6
"""

import sqlalchemy as sa
from alembic import op

revision = "71f4a93c2b80"
down_revision = "5ad72112d5e6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "security_rate_limits",
        sa.Column("key", sa.String(length=128), nullable=False),
        sa.Column("hit_count", sa.Integer(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("hit_count >= 0", name="ck_security_rate_limits_nonnegative"),
        sa.PrimaryKeyConstraint("key"),
    )
    op.create_index(
        "ix_security_rate_limits_expires_at",
        "security_rate_limits",
        ["expires_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_security_rate_limits_expires_at", table_name="security_rate_limits")
    op.drop_table("security_rate_limits")

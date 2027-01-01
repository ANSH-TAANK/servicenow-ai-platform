"""Add missing is_verified column to users.

Revision ID: b7e1c2d3f4a5
Revises: c84a21e9b6d7
"""

from alembic import op

revision = "b7e1c2d3f4a5"
down_revision = "c84a21e9b6d7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Ensure the verification column exists."""

    op.execute(
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS "
        "is_verified BOOLEAN NOT NULL DEFAULT false"
    )

    op.execute("ALTER TABLE users ALTER COLUMN is_verified DROP DEFAULT")


def downgrade() -> None:
    """Prevent accidental loss of user verification data."""

    raise RuntimeError(
        "This corrective migration cannot be safely downgraded "
        "because dropping is_verified may destroy existing "
        "user verification data."
    )

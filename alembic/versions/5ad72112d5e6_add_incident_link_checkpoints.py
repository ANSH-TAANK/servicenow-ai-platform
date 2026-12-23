"""add incident link checkpoints

Revision ID: 5ad72112d5e6
Revises: ddc873ff69e6
Create Date: 2026-12-23 00:16:17.356074

"""

from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# Revision identifiers
revision: str = "5ad72112d5e6"

down_revision: Union[str, Sequence[str], None] = "ddc873ff69e6"

branch_labels: Union[str, Sequence[str], None] = None

depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add persistent incident linking checkpoints."""

    op.add_column(
        "problem_candidates",
        sa.Column(
            "incident_link_checkpoints",
            postgresql.JSONB(),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
    )


def downgrade() -> None:
    """Remove incident linking checkpoints."""

    op.drop_column(
        "problem_candidates",
        "incident_link_checkpoints",
    )

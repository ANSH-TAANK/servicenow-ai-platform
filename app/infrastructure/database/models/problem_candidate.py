"""
Problem Candidate Database Model

Purpose:
- Persist validated Problem candidate snapshots.
- Track human review decisions.
- Bind candidates to a ServiceNow instance.
- Track controlled Problem creation and incident linking.
- Support idempotency and failure reconciliation.
- Preserve reviewer and execution audit information.

This module does not:
- Authorize reviewers.
- Approve or reject candidates.
- Perform Root Cause Analysis.
- Call ServiceNow APIs.
- Execute business logic.
"""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.constants import (
    APPROVAL_REASON_MAX_LENGTH,
    INSTANCE_URL_MAX_LENGTH,
    SERVICENOW_NUMBER_MAX_LENGTH,
    SERVICENOW_SYNC_ERROR_MAX_LENGTH,
    SERVICENOW_SYS_ID_LENGTH,
    TABLE_PROBLEM_CANDIDATES,
    TABLE_USERS,
)
from app.domain.problem.enums import ProblemExecutionStatus, ProblemReviewStatus
from app.infrastructure.database.base import Base
from app.infrastructure.database.mixins import TimestampMixin, UUIDMixin

# ============================================================
# Problem Candidate Model
# ============================================================


class ProblemCandidate(
    UUIDMixin,
    TimestampMixin,
    Base,
):
    """Persist a Problem candidate and its approval lifecycle."""

    __tablename__ = TABLE_PROBLEM_CANDIDATES

    # ========================================================
    # Database Constraints
    # ========================================================

    __table_args__ = (
        UniqueConstraint(
            "instance_url",
            "snapshot_digest",
            name="uq_problem_candidate_instance_snapshot",
        ),
        UniqueConstraint(
            "instance_url",
            "servicenow_sys_id",
            name="uq_problem_candidate_instance_problem",
        ),
        CheckConstraint(
            "snapshot_schema_version >= 1",
            name="ck_problem_candidate_schema_version",
        ),
        CheckConstraint(
            "review_status NOT IN ('approved', 'rejected') "
            "OR "
            "(reviewed_by_id IS NOT NULL "
            "AND reviewed_at IS NOT NULL)",
            name="ck_problem_candidate_review_identity",
        ),
        CheckConstraint(
            "execution_status IN ('not_started', 'blocked') "
            "OR review_status = 'approved'",
            name="ck_problem_candidate_execution_approval",
        ),
        CheckConstraint(
            "execution_status NOT IN "
            "('created', 'linking', 'completed', 'partial_failure') "
            "OR servicenow_sys_id IS NOT NULL",
            name="ck_problem_candidate_created_reference",
        ),
    )

    # ========================================================
    # ServiceNow Instance Identity
    # ========================================================

    instance_url: Mapped[str] = mapped_column(
        String(INSTANCE_URL_MAX_LENGTH),
        nullable=False,
        index=True,
    )

    # ========================================================
    # Candidate Ownership
    # ========================================================

    submitted_by_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(
            f"{TABLE_USERS}.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    # ========================================================
    # Validated Candidate Snapshot
    # ========================================================

    snapshot: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
    )

    snapshot_schema_version: Mapped[int] = mapped_column(
        Integer,
        default=1,
        nullable=False,
    )

    snapshot_digest: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )

    evidence_fingerprint: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )

    # ========================================================
    # Human Review
    # ========================================================

    review_status: Mapped[ProblemReviewStatus] = mapped_column(
        Enum(
            ProblemReviewStatus,
            name="problem_review_status",
            native_enum=False,
            validate_strings=True,
            create_constraint=True,
            values_callable=lambda enum_class: [member.value for member in enum_class],
        ),
        default=ProblemReviewStatus.PENDING,
        nullable=False,
        index=True,
    )

    reviewed_by_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey(
            f"{TABLE_USERS}.id",
            ondelete="RESTRICT",
        ),
        nullable=True,
        index=True,
    )

    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    review_notes: Mapped[str | None] = mapped_column(
        String(APPROVAL_REASON_MAX_LENGTH),
        nullable=True,
    )

    # ========================================================
    # Creation Idempotency
    # ========================================================

    idempotency_key: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        default=uuid.uuid4,
        unique=True,
        nullable=False,
    )

    # ========================================================
    # Execution Tracking
    # ========================================================

    execution_status: Mapped[ProblemExecutionStatus] = mapped_column(
        Enum(
            ProblemExecutionStatus,
            name="problem_execution_status",
            native_enum=False,
            validate_strings=True,
            create_constraint=True,
            values_callable=lambda enum_class: [member.value for member in enum_class],
        ),
        default=ProblemExecutionStatus.NOT_STARTED,
        nullable=False,
        index=True,
    )

    execution_started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    execution_completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    execution_error: Mapped[str | None] = mapped_column(
        String(SERVICENOW_SYNC_ERROR_MAX_LENGTH),
        nullable=True,
    )

    # ========================================================
    # Created ServiceNow Problem Reference
    # ========================================================

    servicenow_sys_id: Mapped[str | None] = mapped_column(
        String(SERVICENOW_SYS_ID_LENGTH),
        nullable=True,
    )

    servicenow_number: Mapped[str | None] = mapped_column(
        String(SERVICENOW_NUMBER_MAX_LENGTH),
        nullable=True,
    )

    # ========================================================
    # Incident Linking Progress
    # ========================================================

    linked_incident_sys_ids: Mapped[list[str]] = mapped_column(
        JSONB,
        default=list,
        nullable=False,
    )

    incident_link_errors: Mapped[dict[str, str]] = mapped_column(
        JSONB,
        default=dict,
        nullable=False,
    )

    incident_link_checkpoints: Mapped[dict[str, dict[str, str]]] = mapped_column(
        JSONB,
        default=dict,
        server_default=text("'{}'::jsonb"),
        nullable=False,
    )

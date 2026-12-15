"""
Incident Resolution Event Database Model

Purpose:
- Store incident resolution callback events.
- Prevent duplicate resolution notifications.
- Track email submission status.
- Maintain callback audit history.
"""

from sqlalchemy import CheckConstraint, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database.base import Base
from app.infrastructure.database.mixins import TimestampMixin, UUIDMixin

# ============================================================
# Incident Resolution Event Model
# ============================================================


class IncidentResolutionEvent(
    UUIDMixin,
    TimestampMixin,
    Base,
):
    """
    Represents a ServiceNow incident resolution event.
    """

    __tablename__ = "incident_resolution_events"

    __table_args__ = (
        CheckConstraint(
            "status IN ('processing', 'sent', 'failed')",
            name="ck_incident_resolution_status",
        ),
    )

    # ========================================================
    # Event Identification
    # ========================================================

    event_id: Mapped[str] = mapped_column(
        String(128),
        unique=True,
        nullable=False,
    )

    # ========================================================
    # ServiceNow Incident Details
    # ========================================================

    incident_sys_id: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        index=True,
    )

    incident_number: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
        index=True,
    )

    caller_sys_id: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        index=True,
    )

    # ========================================================
    # Processing Status
    # ========================================================

    status: Mapped[str] = mapped_column(
        String(20),
        default="processing",
        nullable=False,
        index=True,
    )

    # ========================================================
    # Email Delivery Tracking
    # ========================================================

    email_message_id: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    error_message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

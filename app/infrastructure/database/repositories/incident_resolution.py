"""
Incident Resolution Event Repository

Purpose:
- Provide database access for incident resolution events.
- Atomically register incoming callback events.
- Prevent concurrent duplicate event registration.
- Track email processing outcomes.

This module DOES NOT:
- Send emails.
- Call ServiceNow APIs.
- Contain business logic.
"""

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.models.incident_resolution import (
    IncidentResolutionEvent,
)
from app.infrastructure.database.repositories.base import BaseRepository

# ============================================================
# Incident Resolution Event Repository
# ============================================================


class IncidentResolutionRepository(
    BaseRepository[IncidentResolutionEvent],
):
    """
    Repository for incident resolution callback events.
    """

    def __init__(
        self,
        db: AsyncSession,
    ) -> None:

        super().__init__(
            db=db,
            model=IncidentResolutionEvent,
        )

    # ========================================================
    # Get By Event ID
    # ========================================================

    async def get_by_event_id(
        self,
        event_id: str,
    ) -> IncidentResolutionEvent | None:
        """
        Retrieve an existing resolution event.
        """

        statement = select(
            IncidentResolutionEvent,
        ).where(
            IncidentResolutionEvent.event_id == event_id,
        )

        result = await self._db.execute(
            statement,
        )

        return result.scalar_one_or_none()

    # ========================================================
    # Atomic Event Registration
    # ========================================================

    async def register_event(
        self,
        *,
        event_id: str,
        incident_sys_id: str,
        incident_number: str,
        caller_sys_id: str,
    ) -> IncidentResolutionEvent | None:
        """
        Register a new resolution event atomically.

        Returns:
            IncidentResolutionEvent if registered.

            None if the event already exists.

        The caller is responsible for committing
        the transaction.
        """

        statement = (
            insert(IncidentResolutionEvent)
            .values(
                event_id=event_id,
                incident_sys_id=incident_sys_id,
                incident_number=incident_number,
                caller_sys_id=caller_sys_id,
                status="processing",
            )
            .on_conflict_do_nothing(
                index_elements=["event_id"],
            )
            .returning(IncidentResolutionEvent)
        )

        result = await self._db.execute(
            statement,
        )

        return result.scalar_one_or_none()

    # ========================================================
    # Mark Email As Sent
    # ========================================================

    async def mark_sent(
        self,
        event: IncidentResolutionEvent,
        *,
        email_message_id: str | None = None,
    ) -> IncidentResolutionEvent:
        """
        Record successful email submission.
        """

        event.status = "sent"
        event.email_message_id = email_message_id
        event.error_message = None

        return await self.update(event)

    # ========================================================
    # Mark Processing As Failed
    # ========================================================

    async def mark_failed(
        self,
        event: IncidentResolutionEvent,
        *,
        error_message: str,
    ) -> IncidentResolutionEvent:
        """
        Record a failed resolution notification attempt.
        """

        event.status = "failed"
        event.error_message = error_message

        return await self.update(event)

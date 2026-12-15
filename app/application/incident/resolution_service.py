"""
Incident Resolution Application Service

Purpose:
- Process ServiceNow incident resolution callbacks.
- Identify the original incident caller.
- Prevent duplicate resolution notifications.
- Send resolution emails.
- Maintain persistent callback processing history.
"""

import logging
from html import escape

from sqlalchemy.ext.asyncio import AsyncSession

from app.application.incident.resolution_requests import (
    IncidentResolutionCallbackRequest,
)
from app.application.incident.resolution_responses import (
    IncidentResolutionCallbackResponse,
)
from app.infrastructure.database.repositories.incident_resolution import (
    IncidentResolutionRepository,
)
from app.infrastructure.database.repositories.user import UserRepository
from app.infrastructure.email.models import EmailMessage
from app.infrastructure.email.service import EmailService

logger = logging.getLogger(__name__)


# ============================================================
# Incident Resolution Application Service
# ============================================================


class IncidentResolutionService:

    def __init__(
        self,
        db: AsyncSession,
        email_service: EmailService,
    ) -> None:

        self._db = db

        self._email_service = email_service

        self._users = UserRepository(db)

        self._events = IncidentResolutionRepository(db)

    # ========================================================
    # Process Resolution Callback
    # ========================================================

    async def process_callback(
        self,
        request: IncidentResolutionCallbackRequest,
    ) -> IncidentResolutionCallbackResponse:

        logger.info(
            "Resolution callback received for incident %s",
            request.incident_number,
        )

        # ----------------------------------------------------
        # 1. Identify Original Caller
        # ----------------------------------------------------

        caller = await self._users.get_by_servicenow_sys_id(
            request.caller_sys_id.lower(),
        )

        if (
            caller is None
            or not caller.is_active
            or not caller.is_verified
            or not caller.is_servicenow_user
            or caller.deleted_at is not None
        ):

            logger.warning(
                "Eligible caller not found for incident %s",
                request.incident_number,
            )

            return IncidentResolutionCallbackResponse(
                success=False,
                message="Eligible incident caller not found.",
                incident_number=request.incident_number,
                event_id=request.event_id,
                email_sent=False,
            )

        # Preserve caller details before committing.

        caller_email = caller.email
        caller_name = caller.full_name

        # ----------------------------------------------------
        # 2. Atomically Register Resolution Event
        # ----------------------------------------------------

        event = await self._events.register_event(
            event_id=request.event_id,
            incident_sys_id=request.incident_sys_id.lower(),
            incident_number=request.incident_number,
            caller_sys_id=request.caller_sys_id.lower(),
        )

        # ----------------------------------------------------
        # 3. Handle Duplicate Callback
        # ----------------------------------------------------

        if event is None:

            existing_event = await self._events.get_by_event_id(
                request.event_id,
            )

            if (
                existing_event is None
                or existing_event.incident_sys_id != request.incident_sys_id.lower()
                or existing_event.caller_sys_id != request.caller_sys_id.lower()
                or existing_event.incident_number != request.incident_number
            ):

                return IncidentResolutionCallbackResponse(
                    success=False,
                    message="Resolution event identifier conflict.",
                    incident_number=request.incident_number,
                    event_id=request.event_id,
                    email_sent=False,
                )

            already_sent = existing_event.status == "sent"

            logger.info(
                "Duplicate resolution callback ignored: %s",
                request.event_id,
            )

            return IncidentResolutionCallbackResponse(
                success=already_sent,
                message=(
                    "Resolution email already submitted."
                    if already_sent
                    else "Event already registered; no email resent."
                ),
                incident_number=request.incident_number,
                event_id=request.event_id,
                email_sent=already_sent,
                duplicate=True,
            )

        # Persist event before contacting the email provider.

        await self._db.commit()

        # ----------------------------------------------------
        # 4. Prepare Resolution Email
        # ----------------------------------------------------

        message = EmailMessage(
            to_email=caller_email,
            subject=(f"Incident {request.incident_number} Resolved"),
            template="incident_resolution.html",
            context={
                "full_name": escape(caller_name),
                "incident_number": escape(request.incident_number),
                "short_description": escape(request.short_description),
                "assignment_group": escape(request.assignment_group),
                "resolved_by": escape(request.resolved_by),
                "resolution_code": escape(request.resolution_code),
                "resolution_notes": escape(request.resolution_notes),
                "priority": escape(request.priority),
                "resolved_at": escape(request.resolved_at),
            },
        )

        # ----------------------------------------------------
        # 5. Send Resolution Email
        # ----------------------------------------------------

        try:

            result = await self._email_service.send_email(
                message,
            )

            if not result.success:
                raise RuntimeError("Email provider reported failure.")

        except Exception:

            logger.exception(
                "Resolution email submission failed for %s",
                request.incident_number,
            )

            await self._events.mark_failed(
                event,
                error_message=("Email submission failed or outcome uncertain."),
            )

            await self._db.commit()

            return IncidentResolutionCallbackResponse(
                success=False,
                message="Resolution email submission failed.",
                incident_number=request.incident_number,
                event_id=request.event_id,
                email_sent=False,
            )

        # ----------------------------------------------------
        # 6. Record Successful Email Submission
        # ----------------------------------------------------

        await self._events.mark_sent(
            event,
            email_message_id=result.message_id,
        )

        await self._db.commit()

        logger.info(
            "Resolution email submitted for incident %s",
            request.incident_number,
        )

        # ----------------------------------------------------
        # 7. Return Callback Response
        # ----------------------------------------------------

        return IncidentResolutionCallbackResponse(
            success=True,
            message="Resolution email submitted successfully.",
            incident_number=request.incident_number,
            event_id=request.event_id,
            email_sent=True,
            duplicate=False,
        )

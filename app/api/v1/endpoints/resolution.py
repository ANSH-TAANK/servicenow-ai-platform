"""
Incident Resolution Callback API

Purpose:
- Receive incident resolution callbacks from ServiceNow.
- Authenticate incoming webhook requests.
- Delegate callback processing to the application service.

This module DOES NOT:
- Send emails directly.
- Execute database queries.
- Contain business logic.
"""

import logging

from fastapi import APIRouter, Depends, status

from app.api.dependencies.resolution import get_resolution_service
from app.api.dependencies.webhook_auth import verify_webhook
from app.application.incident.resolution_requests import (
    IncidentResolutionCallbackRequest,
)
from app.application.incident.resolution_responses import (
    IncidentResolutionCallbackResponse,
)
from app.application.incident.resolution_service import IncidentResolutionService

logger = logging.getLogger(__name__)


# ============================================================
# Router Configuration
# ============================================================


router = APIRouter(
    prefix="/servicenow",
    tags=["ServiceNow"],
)


# ============================================================
# Incident Resolution Callback
# ============================================================


@router.post(
    "/incident/resolution/callback",
    response_model=IncidentResolutionCallbackResponse,
    status_code=status.HTTP_200_OK,
    summary="Incident Resolution Callback",
)
async def incident_resolution_callback(
    request: IncidentResolutionCallbackRequest,
    _: None = Depends(verify_webhook),
    service: IncidentResolutionService = Depends(
        get_resolution_service,
    ),
) -> IncidentResolutionCallbackResponse:
    """
    Process an authenticated incident resolution callback.
    """

    response = await service.process_callback(request)

    logger.info(
        "Resolution callback processed: incident=%s "
        "success=%s duplicate=%s email_sent=%s",
        response.incident_number,
        response.success,
        response.duplicate,
        response.email_sent,
    )

    return response

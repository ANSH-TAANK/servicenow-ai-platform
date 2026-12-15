"""
Incident Resolution Dependencies

Purpose:
- Provide dependency injection for the
  incident resolution application service.
- Reuse existing database and email dependencies.

This module DOES NOT:
- Process resolution callbacks.
- Send emails directly.
- Contain business logic.
"""

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.email import get_email_service
from app.application.incident.resolution_service import IncidentResolutionService
from app.infrastructure.database.session import get_db
from app.infrastructure.email.service import EmailService

# ============================================================
# Incident Resolution Service Dependency
# ============================================================


def get_resolution_service(
    db: AsyncSession = Depends(get_db),
    email_service: EmailService = Depends(get_email_service),
) -> IncidentResolutionService:
    """
    Provide the incident resolution application service.
    """

    return IncidentResolutionService(
        db=db,
        email_service=email_service,
    )

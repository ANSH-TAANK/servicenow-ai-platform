"""
ServiceNow Assignment Service

Purpose:
- Resolve AI-suggested assignment groups.
- Call the ServiceNow Incident Assignment Routing API.
- Return verified ServiceNow group references.
"""

from pydantic import BaseModel, Field

from app.core.logging import get_logger
from app.exceptions.servicenow import ServiceNowAPIError
from app.infrastructure.servicenow.client import ServiceNowClient
from app.infrastructure.servicenow.endpoints import INCIDENT_ASSIGNMENT_ROUTING

logger = get_logger(__name__)


class ResolvedAssignmentGroup(BaseModel):
    sys_id: str = Field(min_length=32, max_length=32)
    name: str


class ServiceNowAssignmentService:
    """
    Resolves AI group suggestions using
    the ServiceNow routing API.
    """

    def __init__(self, client: ServiceNowClient) -> None:
        self._client = client

    def resolve(
        self,
        *,
        suggested_group: str,
        category: str,
        subcategory: str,
    ) -> ResolvedAssignmentGroup:
        logger.info("Resolving ServiceNow assignment group.")

        response = self._client.post(
            endpoint=INCIDENT_ASSIGNMENT_ROUTING,
            json={
                "assignment_group": suggested_group,
                "category": category,
                "subcategory": subcategory,
            },
        )

        # ServiceNow Scripted REST API response wrapper
        result = response.json().get("result", {})

        if not result.get("success") or not result.get("resolved"):
            raise ServiceNowAPIError(
                "ServiceNow could not resolve the assignment group."
            )

        group = result.get("assignment_group")

        if not isinstance(group, dict):
            raise ServiceNowAPIError("ServiceNow returned an invalid assignment group.")

        try:
            resolved = ResolvedAssignmentGroup.model_validate(group)
        except ValueError as exc:
            raise ServiceNowAPIError(
                "ServiceNow returned invalid assignment group data."
            ) from exc

        logger.info(
            "Assignment group resolved: %s.",
            resolved.name,
        )

        return resolved

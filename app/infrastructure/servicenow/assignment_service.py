"""
ServiceNow Assignment Service

Purpose:
- Resolve AI-suggested assignment groups.
- Validate groups through ServiceNow routing API.
- Resolve a unique active group member for assignment.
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
    Resolve ServiceNow assignment groups and eligible assignees.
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

    def resolve_assignee(
        self,
        *,
        group_sys_id: str,
    ) -> str | None:
        """
        Assign only when the group has exactly one
        unique member and that member is active.

        Return the user's sys_id, or None if the
        group cannot be safely auto-assigned.
        """

        if len(group_sys_id) != 32:
            raise ServiceNowAPIError("Invalid assignment group sys_id.")

        response = self._client.get(
            endpoint="/api/now/table/sys_user_grmember",
            params={
                "sysparm_query": f"group={group_sys_id}",
                "sysparm_fields": "user",
                "sysparm_limit": "2",
                "sysparm_display_value": "false",
            },
        )

        memberships = response.json().get("result")

        if not isinstance(memberships, list):
            raise ServiceNowAPIError("Invalid group membership response.")

        # More than one membership requires a separate
        # workload-based assignment policy.
        if len(memberships) != 1:
            logger.info(
                "Auto-assignment skipped: group has " "zero or multiple memberships."
            )
            return None

        user_reference = memberships[0].get("user")

        # ServiceNow reference fields may be strings
        # or objects containing a 'value' field.
        if isinstance(user_reference, dict):
            user_sys_id = user_reference.get("value")
        else:
            user_sys_id = user_reference

        if not isinstance(user_sys_id, str) or len(user_sys_id) != 32:
            logger.warning("Auto-assignment skipped: invalid user reference.")
            return None

        user_response = self._client.get(
            endpoint=f"/api/now/table/sys_user/{user_sys_id}",
            params={
                "sysparm_fields": "sys_id,active",
                "sysparm_display_value": "false",
            },
        )

        user = user_response.json().get("result")

        if not isinstance(user, dict):
            raise ServiceNowAPIError("Invalid ServiceNow user response.")

        active = user.get("active")

        if active not in (True, "true", "1", 1):
            logger.info("Auto-assignment skipped: group member is inactive.")
            return None

        logger.info("Unique active group member resolved for assignment.")

        return user_sys_id

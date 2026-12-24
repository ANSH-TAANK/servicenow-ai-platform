"""
ServiceNow User Service

Purpose:
- Manage ServiceNow user operations.
- Encapsulate all interactions with the ServiceNow sys_user table.
"""

import re

from app.core.logging import get_logger
from app.infrastructure.servicenow.client import ServiceNowClient
from app.infrastructure.servicenow.endpoints import USER
from app.infrastructure.servicenow.models import ServiceNowUser

logger = get_logger(__name__)

# Only send addresses whose characters are literal in an encoded query.
# Other valid email formats can still register and request manual access.
_SAFE_EMAIL = re.compile(r"[A-Za-z0-9._+-]+@[A-Za-z0-9.-]+", re.ASCII)
_SYS_ID = re.compile(r"[0-9a-fA-F]{32}", re.ASCII)

# ============================================================
# ServiceNow User Fields
# ============================================================

USER_FIELDS = ",".join(
    (
        "sys_id",
        "user_name",
        "email",
        "first_name",
        "last_name",
        "active",
    )
)

# ============================================================
# ServiceNow User Service
# ============================================================


class ServiceNowUserService:
    """
    Service responsible for managing
    ServiceNow user operations.
    """

    def __init__(
        self,
        client: ServiceNowClient,
    ) -> None:
        """
        Initialize the ServiceNow user service.
        """

        self._client = client

    # ============================================================
    # Find User by Email
    # ============================================================

    def find_by_email(
        self,
        email: str,
    ) -> ServiceNowUser | None:
        """
        Retrieve a ServiceNow user by email.

        Returns:
            ServiceNowUser if found, otherwise None.
        """

        if not isinstance(email, str) or not _SAFE_EMAIL.fullmatch(email):
            logger.warning("Email is not eligible for automatic ServiceNow lookup.")
            return None

        response = self._client.get(
            endpoint=USER,
            params={
                "sysparm_query": f"email={email}",
                "sysparm_fields": USER_FIELDS,
                # Read two to detect ambiguous matches, including inactive duplicates.
                "sysparm_limit": "2",
            },
        )

        payload = response.json()
        records = payload.get("result") if isinstance(payload, dict) else None
        if not isinstance(records, list) or len(records) != 1:
            return None

        record = records[0]
        if not isinstance(record, dict):
            return None

        returned_email = record.get("email")
        sys_id = record.get("sys_id")
        username = record.get("user_name")
        active = record.get("active")
        if (
            not isinstance(returned_email, str)
            or returned_email.lower() != email.lower()
            or not isinstance(sys_id, str)
            or not _SYS_ID.fullmatch(sys_id)
            or not isinstance(username, str)
            or not username.strip()
            or not (active is True or (
                isinstance(active, str) and active.lower() == "true"
            ))
        ):
            logger.warning("ServiceNow lookup did not return an eligible identity.")
            return None

        return self._map_user(record)

    # ============================================================
    # Map ServiceNow User
    # ============================================================

    def _map_user(
        self,
        data: dict,
    ) -> ServiceNowUser:
        """
        Convert a ServiceNow user record into
        a ServiceNowUser model.
        """

        return ServiceNowUser(
            sys_id=data["sys_id"].lower(),
            username=data["user_name"],
            email=data["email"],
            first_name=data.get("first_name"),
            last_name=data.get("last_name"),
            active=(
                data.get("active") is True
                or (
                    isinstance(data.get("active"), str)
                    and data["active"].lower() == "true"
                )
            ),
        )

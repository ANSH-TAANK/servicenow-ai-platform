"""
Incident Resolution Callback Requests

Purpose:
- Define the payload received from ServiceNow
  when an incident is resolved.
"""

from pydantic import BaseModel, Field


class IncidentResolutionCallbackRequest(BaseModel):
    """
    Request received when a ServiceNow incident
    transitions to the Resolved state.
    """

    incident_sys_id: str = Field(
        ...,
        pattern=r"^[a-fA-F0-9]{32}$",
    )

    incident_number: str = Field(
        ...,
        min_length=1,
        max_length=40,
    )

    caller_sys_id: str = Field(
        ...,
        pattern=r"^[a-fA-F0-9]{32}$",
    )

    short_description: str = Field(
        ...,
        min_length=1,
        max_length=500,
    )

    assignment_group: str = Field(
        ...,
        min_length=1,
        max_length=255,
    )

    resolved_by: str = Field(
        ...,
        min_length=1,
        max_length=255,
    )

    resolution_code: str = Field(
        ...,
        min_length=1,
        max_length=255,
    )

    resolution_notes: str = Field(
        ...,
        min_length=1,
        max_length=10000,
    )

    priority: str = Field(
        ...,
        max_length=50,
    )

    resolved_at: str = Field(
        ...,
        min_length=1,
        max_length=50,
    )

    event_id: str = Field(
        ...,
        min_length=1,
        max_length=128,
    )

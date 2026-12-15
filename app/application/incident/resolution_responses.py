"""
Incident Resolution Callback Responses

Purpose:
- Define responses returned after processing
  ServiceNow incident resolution callbacks.
"""

from pydantic import BaseModel

# ============================================================
# Incident Resolution Callback Response
# ============================================================


class IncidentResolutionCallbackResponse(BaseModel):
    """
    Response returned after processing an
    incident resolution callback.
    """

    success: bool

    message: str

    incident_number: str

    event_id: str

    email_sent: bool = False

    duplicate: bool = False

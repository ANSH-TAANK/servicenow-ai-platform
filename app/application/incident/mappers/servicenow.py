"""
Incident Application Mapper

Purpose:
- Convert AI predictions into ServiceNow request models.
- Normalize category and subcategory values.
- Preserve all other incident prediction fields.
"""

from app.infrastructure.ai.models import AIProviderResponse
from app.infrastructure.servicenow.classification import (
    ServiceNowClassificationResolver,
)
from app.infrastructure.servicenow.models import IncidentCreateRequest

# ============================================================
# Classification Resolver
# ============================================================

classification_resolver = ServiceNowClassificationResolver()


# ============================================================
# Incident Mapper
# ============================================================


def map_prediction_to_servicenow_request(
    prediction: AIProviderResponse,
    caller_id: str | None = None,
) -> IncidentCreateRequest:
    """
    Convert an AI prediction into a ServiceNow incident request.

    Category and subcategory are normalized to valid
    ServiceNow choice values before incident creation.
    """

    incident = prediction.prediction

    # --------------------------------------------------------
    # Resolve Category and Subcategory
    # --------------------------------------------------------

    classification = classification_resolver.resolve(
        category=incident.category,
        subcategory=incident.subcategory,
    )

    # --------------------------------------------------------
    # Build ServiceNow Request
    # --------------------------------------------------------

    return IncidentCreateRequest(
        short_description=incident.short_description,
        description=incident.description,
        category=classification.category,
        subcategory=classification.subcategory,
        assignment_group=incident.assignment_group,
        impact=incident.impact.value,
        urgency=incident.urgency.value,
        caller_id=caller_id,
    )

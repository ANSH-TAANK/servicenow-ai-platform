"""
Problem Management Domain Entities

Purpose:

- Represent Problem Management domain objects.
- Store Problem details and Root Cause Analysis results.
- Keep domain entities independent of infrastructure.

This module DOES NOT:

- Define API request or response schemas.
- Define database models.
- Call ServiceNow APIs.
"""

from dataclasses import dataclass, field

from app.domain.problem.enums import AnalysisOutcome, RCAStatus

# ============================================================
# Problem Entity
# ============================================================


@dataclass
class Problem:
    """
    Represents a recurring issue identified from incidents.
    """

    short_description: str
    description: str

    category: str | None = None
    business_service: str | None = None
    configuration_item: str | None = None

    supporting_incident_sys_ids: list[str] = field(
        default_factory=list,
    )

    servicenow_sys_id: str | None = None
    servicenow_number: str | None = None


# ============================================================
# Root Cause Analysis Entity
# ============================================================


@dataclass
class RCAAnalysis:
    """
    Represents the Root Cause Analysis of a Problem.
    """

    status: RCAStatus
    outcome: AnalysisOutcome

    root_cause: str | None = None
    cause_notes: str | None = None
    workaround: str | None = None
    fix_recommendation: str | None = None

    confidence: float = 0.0

    evidence_incident_sys_ids: list[str] = field(
        default_factory=list,
    )

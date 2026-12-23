"""
Shared RCA Evidence Validation

Purpose:
- Validate structured Root Cause Analysis results.
- Enforce completed root cause identification.
- Validate supporting incident identifiers.
- Retain only RCA-supported incidents.
- Share validation between analysis and creation workflows.

This module does not:
- Authorize Problem creation.
- Establish causal correctness.
- Create or update ServiceNow records.
"""

from dataclasses import dataclass

from app.core.logging import get_logger
from app.domain.problem.entities import RCAAnalysis
from app.domain.problem.enums import AnalysisOutcome, RCAStatus
from app.infrastructure.ai.rca_models import RCAProviderOutput

logger = get_logger(__name__)


# ============================================================
# Validated RCA Evidence
# ============================================================


@dataclass
class ValidatedRCAEvidence:
    """Structurally validated RCA output and supporting incidents."""

    output: RCAProviderOutput
    retained_incidents: list[dict]


# ============================================================
# Shared RCA Evidence Validator
# ============================================================


def validate_rca_evidence(
    *,
    analysis: RCAAnalysis,
    incidents: list[dict],
    minimum_incidents: int = 5,
) -> ValidatedRCAEvidence | None:
    """
    Validate RCA output and retain supporting incidents.

    Structural validation does not establish causal correctness.
    Human review is still required before Problem creation.
    """

    # --------------------------------------------------------
    # Minimum incident threshold
    # --------------------------------------------------------

    if (
        isinstance(minimum_incidents, bool)
        or not isinstance(minimum_incidents, int)
        or minimum_incidents < 5
    ):
        raise ValueError(
            "Minimum incident threshold must be " "an integer of at least 5."
        )

    # --------------------------------------------------------
    # Structured RCA validation
    # --------------------------------------------------------

    try:
        validated_output = RCAProviderOutput(
            status=analysis.status,
            outcome=analysis.outcome,
            root_cause=analysis.root_cause,
            cause_notes=analysis.cause_notes,
            workaround=analysis.workaround,
            fix_recommendation=analysis.fix_recommendation,
            confidence=analysis.confidence,
            evidence_incident_sys_ids=(analysis.evidence_incident_sys_ids),
        )

    except ValueError:
        logger.warning("RCA candidate rejected: invalid structured output.")
        return None

    # --------------------------------------------------------
    # RCA status and outcome
    # --------------------------------------------------------

    if validated_output.status != RCAStatus.COMPLETED:
        logger.info("RCA candidate rejected: analysis is not completed.")
        return None

    if validated_output.outcome != AnalysisOutcome.ROOT_CAUSE_IDENTIFIED:
        logger.info(
            "RCA candidate rejected: common root cause " "has not been identified."
        )
        return None

    # --------------------------------------------------------
    # Original incident lookup
    # --------------------------------------------------------

    incident_lookup: dict[str, dict] = {}

    for incident in incidents:

        incident_id = incident.get("sys_id")

        if (
            not isinstance(incident_id, str)
            or not incident_id.strip()
            or incident_id != incident_id.strip()
        ):
            continue

        if incident_id in incident_lookup:
            logger.warning(
                "RCA candidate rejected: duplicate source " "incident identifiers."
            )
            return None

        incident_lookup[incident_id] = incident

    # --------------------------------------------------------
    # Evidence identifier validation
    # --------------------------------------------------------

    evidence_ids = validated_output.evidence_incident_sys_ids

    unknown_ids = set(evidence_ids) - set(incident_lookup)

    if unknown_ids:
        logger.warning(
            "RCA candidate rejected: evidence contains " "unknown incident identifiers."
        )
        return None

    # --------------------------------------------------------
    # Supporting incident threshold
    # --------------------------------------------------------

    if len(evidence_ids) < minimum_incidents:

        logger.info(
            "RCA candidate rejected: %s supporting incidents "
            "found, but %s required.",
            len(evidence_ids),
            minimum_incidents,
        )

        return None

    # --------------------------------------------------------
    # Retain validated supporting incidents
    # --------------------------------------------------------

    evidence_id_set = set(evidence_ids)

    retained_incidents = [
        incident
        for incident_id, incident in incident_lookup.items()
        if incident_id in evidence_id_set
    ]

    logger.info(
        "RCA structural validation passed. "
        "Original incidents: %s, retained incidents: %s. "
        "Causal evidence review is still required.",
        len(incidents),
        len(retained_incidents),
    )

    return ValidatedRCAEvidence(
        output=validated_output,
        retained_incidents=retained_incidents,
    )

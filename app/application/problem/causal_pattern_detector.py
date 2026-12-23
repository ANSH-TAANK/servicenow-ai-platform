"""
Causal Incident Pattern Detector

Purpose:
- Extract structured causal evidence.
- Group incidents using documented failure mechanisms.
- Recover missed recurring incident patterns.
- Validate AI-generated group membership.
- Preserve minimum supporting incident requirements.
- Prevent overlapping or fabricated incident groups.

This module DOES NOT:
- Confirm root causes.
- Perform final RCA.
- Authorize Problem creation.
- Modify ServiceNow records.
"""

import json
from typing import Protocol

from app.application.problem.causal_evidence import (
    CausalEvidenceContract,
    IncidentCausalEvidence,
)
from app.core.logging import get_logger

logger = get_logger(__name__)


# ============================================================
# Causal Evidence Provider Interface
# ============================================================


class CausalEvidenceProvider(Protocol):

    def extract(
        self,
        incidents: list[dict],
    ) -> tuple[IncidentCausalEvidence, ...]: ...


# ============================================================
# Causal Grouping Provider Interface
# ============================================================


class CausalGroupingProvider(Protocol):

    def group(
        self,
        *,
        incidents: list[dict],
        evidence: tuple[IncidentCausalEvidence, ...],
    ) -> str: ...


# ============================================================
# Causal Incident Pattern Detector
# ============================================================


class CausalIncidentPatternDetector:
    """
    Build preliminary recurring incident groups using
    AI-assisted causal evidence comparison.

    Recovery grouping reuses previously extracted causal
    evidence to recover missed recurring incident patterns.
    """

    MAX_INCIDENTS = 64

    MAX_RECOVERY_ATTEMPTS = 2

    def __init__(
        self,
        evidence_provider: CausalEvidenceProvider,
        grouping_provider: CausalGroupingProvider,
    ) -> None:

        self._evidence_provider = evidence_provider

        self._grouping_provider = grouping_provider

    # ========================================================
    # Incident Preparation
    # ========================================================

    @staticmethod
    def _prepare_incidents(
        incidents: list[dict],
    ) -> list[dict]:

        unique_incidents = {}

        for incident in incidents:

            if not isinstance(incident, dict):
                continue

            try:

                incident_id = CausalEvidenceContract._validate_sys_id(
                    incident.get("sys_id")
                )

            except ValueError:
                continue

            short_description = incident.get("short_description")

            if not isinstance(short_description, str) or not short_description.strip():
                continue

            unique_incidents[incident_id] = incident

        return [
            unique_incidents[incident_id] for incident_id in sorted(unique_incidents)
        ]

    # ========================================================
    # Extraction Identity Validation
    # ========================================================

    @staticmethod
    def _validate_extracted_evidence(
        *,
        incidents: list[dict],
        evidence: tuple[IncidentCausalEvidence, ...],
    ) -> None:

        expected_ids = {incident["sys_id"] for incident in incidents}

        actual_ids = [item.incident_sys_id for item in evidence]

        if len(actual_ids) != len(set(actual_ids)):

            raise ValueError("Duplicate extracted incident identifiers.")

        if set(actual_ids) != expected_ids:

            raise ValueError("Causal extraction incident identity mismatch.")

    # ========================================================
    # Grouping Response Validation
    # ========================================================

    @staticmethod
    def _parse_groups(
        *,
        response_text: str,
        eligible_incident_ids: set[str],
    ) -> list[list[str]]:

        try:

            payload = json.loads(
                response_text,
                object_pairs_hook=(CausalEvidenceContract._reject_duplicate_keys),
            )

        except json.JSONDecodeError as exc:

            raise ValueError("Invalid causal grouping JSON.") from exc

        if not isinstance(payload, dict) or set(payload) != {
            "groups",
            "unassigned_incident_sys_ids",
        }:

            raise ValueError("Invalid causal grouping structure.")

        groups = payload["groups"]

        unassigned = payload["unassigned_incident_sys_ids"]

        if not isinstance(groups, list) or not isinstance(unassigned, list):

            raise ValueError("Invalid causal grouping collections.")

        seen_ids: set[str] = set()

        validated_groups: list[list[str]] = []

        def register_id(value: object) -> str:

            incident_id = CausalEvidenceContract._validate_sys_id(value)

            if incident_id not in eligible_incident_ids:

                raise ValueError("Unknown or ineligible grouped incident.")

            if incident_id in seen_ids:

                raise ValueError("Incident appears more than once.")

            seen_ids.add(incident_id)

            return incident_id

        for group in groups:

            if not isinstance(group, dict) or set(group) != {
                "cause_signature",
                "incident_sys_ids",
            }:

                raise ValueError("Invalid causal group.")

            signature = group["cause_signature"]

            if (
                not isinstance(signature, str)
                or not signature.strip()
                or len(signature) > 200
            ):

                raise ValueError("Invalid group cause signature.")

            incident_ids = group["incident_sys_ids"]

            if not isinstance(incident_ids, list) or len(incident_ids) < 2:

                raise ValueError("A causal group requires " "at least two incidents.")

            validated_groups.append(
                [register_id(incident_id) for incident_id in incident_ids]
            )

        for incident_id in unassigned:

            register_id(incident_id)

        if seen_ids != eligible_incident_ids:

            raise ValueError("Grouping response omitted eligible incidents.")

        return validated_groups

    # ========================================================
    # Bounded Recovery Grouping
    # ========================================================

    def _group_with_recovery(
        self,
        *,
        incidents: list[dict],
        evidence: tuple[IncidentCausalEvidence, ...],
        minimum_incidents: int,
    ) -> list[list[dict]]:
        """
        Perform primary grouping followed by bounded recovery
        grouping over remaining eligible incidents.

        Previously accepted groups are preserved.

        Remaining incidents include unassigned incidents
        and incidents belonging to smaller provisional groups.
        """

        incidents_by_id = {incident["sys_id"]: incident for incident in incidents}

        evidence_by_id = {item.incident_sys_id: item for item in evidence}

        remaining_ids = set(incidents_by_id)

        accepted_groups: list[list[str]] = []

        maximum_attempts = 1 + self.MAX_RECOVERY_ATTEMPTS

        attempts_used = 0

        for attempt in range(1, maximum_attempts + 1):

            if len(remaining_ids) < minimum_incidents:

                break

            attempts_used += 1

            ordered_ids = sorted(remaining_ids)

            current_incidents = [
                incidents_by_id[incident_id] for incident_id in ordered_ids
            ]

            current_evidence = tuple(
                evidence_by_id[incident_id] for incident_id in ordered_ids
            )

            phase = "primary" if attempt == 1 else "recovery"

            logger.info(
                "Starting %s causal grouping. "
                "Attempt: %s/%s. "
                "Remaining incidents: %s.",
                phase,
                attempt,
                maximum_attempts,
                len(current_incidents),
            )

            response_text = self._grouping_provider.group(
                incidents=current_incidents,
                evidence=current_evidence,
            )

            groups = self._parse_groups(
                response_text=response_text,
                eligible_incident_ids=remaining_ids,
            )

            newly_accepted_groups = 0

            newly_assigned_ids: set[str] = set()

            for group in groups:

                if len(group) < minimum_incidents:

                    # Preserve smaller groups for recovery.
                    continue

                accepted_groups.append(sorted(group))

                newly_assigned_ids.update(group)

                newly_accepted_groups += 1

            remaining_ids.difference_update(newly_assigned_ids)

            logger.info(
                "Causal grouping attempt completed. "
                "Phase: %s. "
                "Provisional groups: %s. "
                "Newly accepted groups: %s. "
                "Newly assigned incidents: %s. "
                "Remaining incidents: %s.",
                phase,
                len(groups),
                newly_accepted_groups,
                len(newly_assigned_ids),
                len(remaining_ids),
            )

            # No progress does not immediately terminate
            # grouping because AI responses can vary.
            # The fixed maximum attempt count prevents
            # unbounded retries.

        recurring_patterns = [
            [incidents_by_id[incident_id] for incident_id in group]
            for group in accepted_groups
        ]

        recurring_patterns.sort(key=lambda cluster: cluster[0]["sys_id"])

        logger.info(
            "Bounded causal grouping completed. "
            "Grouping attempts: %s. "
            "Recovery attempts: %s. "
            "Recurring patterns: %s. "
            "Unassigned eligible incidents: %s.",
            attempts_used,
            max(0, attempts_used - 1),
            len(recurring_patterns),
            len(remaining_ids),
        )

        return recurring_patterns

    # ========================================================
    # Public Pattern Detection
    # ========================================================

    def detect_patterns(
        self,
        incidents: list[dict],
        minimum_incidents: int = 5,
    ) -> list[list[dict]]:

        if (
            isinstance(minimum_incidents, bool)
            or not isinstance(minimum_incidents, int)
            or minimum_incidents < 5
        ):

            raise ValueError(
                "Minimum incident threshold must be " "an integer of at least 5."
            )

        ordered_incidents = self._prepare_incidents(incidents)

        if len(ordered_incidents) < minimum_incidents:

            return []

        # Experimental bounded grouping workflow.
        # Larger datasets require a separate scalable
        # candidate retrieval strategy.

        if len(ordered_incidents) > self.MAX_INCIDENTS:

            raise ValueError("Causal grouping incident limit exceeded.")

        # ----------------------------------------------------
        # Extract causal evidence exactly once
        # ----------------------------------------------------

        evidence = self._evidence_provider.extract(ordered_incidents)

        self._validate_extracted_evidence(
            incidents=ordered_incidents,
            evidence=evidence,
        )

        eligible_evidence = tuple(item for item in evidence if item.has_explicit_cause)

        eligible_ids = {item.incident_sys_id for item in eligible_evidence}

        if len(eligible_ids) < minimum_incidents:

            logger.info(
                "Causal grouping skipped. " "Explicit causal evidence: %s.",
                len(eligible_ids),
            )

            return []

        eligible_incidents = [
            incident
            for incident in ordered_incidents
            if incident["sys_id"] in eligible_ids
        ]

        # ----------------------------------------------------
        # Primary grouping and bounded recovery
        # ----------------------------------------------------

        recurring_patterns = self._group_with_recovery(
            incidents=eligible_incidents,
            evidence=eligible_evidence,
            minimum_incidents=minimum_incidents,
        )

        logger.info(
            "Causal pattern detection completed. "
            "Incidents: %s, "
            "Explicit causes: %s, "
            "Recurring patterns: %s.",
            len(ordered_incidents),
            len(eligible_ids),
            len(recurring_patterns),
        )

        return recurring_patterns

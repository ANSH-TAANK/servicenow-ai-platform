"""
Rule Engine RCA Provider

Purpose:
- Provide a conservative deterministic RCA fallback.
- Identify repeated historical resolution notes.
- Validate unique supporting incident evidence.
- Avoid unsupported root cause conclusions.
"""

import re
from collections import defaultdict

from app.core.logging import get_logger
from app.domain.problem.entities import Problem, RCAAnalysis
from app.domain.problem.enums import AnalysisOutcome, RCAStatus

logger = get_logger(__name__)


class RuleEngineRCAProvider:
    """Conservative, deterministic fallback for RCA."""

    MIN_SUPPORTING_INCIDENTS = 2

    MIN_RESOLUTION_LENGTH = 15

    WORKAROUND_CONFIDENCE = 0.55

    def analyze(
        self,
        problem: Problem,
        incidents: list[dict],
    ) -> RCAAnalysis:
        """Identify repeated historical resolution notes."""

        logger.info("Running deterministic RCA fallback.")

        resolution_groups: dict[str, list[dict]] = defaultdict(list)

        seen_incident_ids: set[str] = set()

        # ----------------------------------------------------
        # Collect valid and unique historical evidence
        # ----------------------------------------------------

        for incident in incidents:

            incident_id = incident.get("sys_id")

            # Missing or invalid incident identifiers cannot
            # contribute to supporting evidence.

            if not isinstance(incident_id, str):
                continue

            if not incident_id.strip():
                continue

            if incident_id != incident_id.strip():
                continue

            # Prevent duplicate incidents from inflating
            # the supporting evidence count.

            if incident_id in seen_incident_ids:
                continue

            close_notes = incident.get("close_notes")

            # Missing or invalid resolution notes do not
            # provide usable historical resolution evidence.

            if not isinstance(close_notes, str):
                continue

            if not close_notes.strip():
                continue

            normalized = self._normalize(close_notes)

            if len(normalized) < self.MIN_RESOLUTION_LENGTH:
                continue

            seen_incident_ids.add(incident_id)

            resolution_groups[normalized].append(incident)

        # ----------------------------------------------------
        # Identify repeated historical resolutions
        # ----------------------------------------------------

        repeated_groups = [
            group
            for group in resolution_groups.values()
            if len(group) >= self.MIN_SUPPORTING_INCIDENTS
        ]

        # ----------------------------------------------------
        # Insufficient evidence
        # ----------------------------------------------------

        if not repeated_groups:

            logger.info("Insufficient historical evidence for RCA.")

            return RCAAnalysis(
                status=RCAStatus.INCONCLUSIVE,
                outcome=AnalysisOutcome.INSUFFICIENT_EVIDENCE,
                confidence=0.0,
                evidence_incident_sys_ids=[],
            )

        # ----------------------------------------------------
        # Select the most frequently repeated resolution
        # ----------------------------------------------------

        best_group = max(
            repeated_groups,
            key=len,
        )

        original_note = best_group[0]["close_notes"].strip()

        evidence_ids = [incident["sys_id"] for incident in best_group]

        logger.info(
            "Repeated resolution note found in %s " "unique supporting incidents.",
            len(evidence_ids),
        )

        # ----------------------------------------------------
        # Return conservative workaround evidence
        # ----------------------------------------------------

        return RCAAnalysis(
            status=RCAStatus.COMPLETED,
            outcome=AnalysisOutcome.WORKAROUND_IDENTIFIED,
            root_cause=None,
            cause_notes=(
                "A repeated historical resolution note was found "
                "across unique supporting incidents. "
                "This is supporting evidence, not a confirmed "
                "root cause."
            ),
            workaround=original_note,
            fix_recommendation=None,
            confidence=self.WORKAROUND_CONFIDENCE,
            evidence_incident_sys_ids=evidence_ids,
        )

    # --------------------------------------------------------
    # Text Normalization
    # --------------------------------------------------------

    @staticmethod
    def _normalize(text: str) -> str:
        """Normalize text for exact comparison."""

        text = text.lower()

        text = re.sub(
            r"[^a-z0-9\s]",
            " ",
            text,
        )

        return " ".join(text.split())

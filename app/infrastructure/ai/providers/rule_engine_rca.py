import re
from collections import defaultdict

from app.core.logging import get_logger
from app.domain.problem.entities import Problem, RCAAnalysis
from app.domain.problem.enums import AnalysisOutcome, RCAStatus

logger = get_logger(__name__)


class RuleEngineRCAProvider:
    """Conservative, deterministic fallback for RCA."""

    MIN_SUPPORTING_INCIDENTS = 2

    def analyze(
        self,
        problem: Problem,
        incidents: list[dict],
    ) -> RCAAnalysis:
        """Identify repeated historical resolution notes."""

        logger.info("Running deterministic RCA fallback.")

        resolution_groups = defaultdict(list)

        for incident in incidents:
            close_notes = incident.get("close_notes") or ""

            if not close_notes.strip():
                continue

            normalized = self._normalize(close_notes)

            if len(normalized) < 15:
                continue

            resolution_groups[normalized].append(incident)

        # Find the most frequently repeated resolution note.
        repeated_groups = [
            group
            for group in resolution_groups.values()
            if len(group) >= self.MIN_SUPPORTING_INCIDENTS
        ]

        if not repeated_groups:
            logger.info("Insufficient historical evidence for RCA.")

            return RCAAnalysis(
                status=RCAStatus.INCONCLUSIVE,
                outcome=AnalysisOutcome.INSUFFICIENT_EVIDENCE,
                confidence=0.0,
                evidence_incident_sys_ids=[],
            )

        best_group = max(
            repeated_groups,
            key=len,
        )

        original_note = best_group[0].get("close_notes", "").strip()

        evidence_ids = [
            incident["sys_id"] for incident in best_group if incident.get("sys_id")
        ]

        logger.info(
            "Repeated resolution note found in %s incidents.",
            len(evidence_ids),
        )

        return RCAAnalysis(
            status=RCAStatus.COMPLETED,
            outcome=AnalysisOutcome.WORKAROUND_IDENTIFIED,
            root_cause=None,
            cause_notes=(
                "A repeated historical resolution note was found. "
                "This is supporting evidence, not a confirmed root cause."
            ),
            workaround=original_note,
            fix_recommendation=None,
            confidence=0.55,
            evidence_incident_sys_ids=evidence_ids,
        )

    @staticmethod
    def _normalize(text: str) -> str:
        """Normalize text for exact comparison."""

        text = text.lower()
        text = re.sub(r"[^a-z0-9\s]", " ", text)
        return " ".join(text.split())

"""
Problem Management Application Service

Purpose:
- Identify recurring patterns in historical incidents.
- Filter patterns using a minimum incident threshold.
- Compare candidates with existing ServiceNow Problems.
- Provide an injectable RCA provider interface.
- Coordinate intelligent incident pattern detection.

It does not create or update
ServiceNow records.
"""

import re
from typing import Protocol

from app.application.problem.pattern_detector import IncidentPatternDetector
from app.application.problem.requests import ProblemAnalysisRequest
from app.application.problem.responses import ProblemAnalysisResponse
from app.core.logging import get_logger
from app.domain.problem.entities import Problem, RCAAnalysis
from app.infrastructure.servicenow.problem_service import ServiceNowProblemService

logger = get_logger(__name__)


class RCAProvider(Protocol):
    """Interface for interchangeable RCA providers."""

    def analyze(
        self,
        *,
        problem: Problem,
        incidents: list[dict],
    ) -> RCAAnalysis:
        """Analyse a recurring incident pattern and return its RCA."""
        ...


class ProblemManagementService:
    """Coordinate recurring incident detection and RCA."""

    def __init__(
        self,
        servicenow_service: ServiceNowProblemService,
        rca_provider: RCAProvider | None = None,
        pattern_detector: IncidentPatternDetector | None = None,
    ) -> None:
        self._servicenow_service = servicenow_service
        self._rca_provider = rca_provider
        self._pattern_detector = (
            pattern_detector
            if pattern_detector is not None
            else IncidentPatternDetector()
        )

    # ------------------------------------------------------------------
    # Text Normalization
    # ------------------------------------------------------------------

    @staticmethod
    def _normalize_text(value: str | None) -> str:
        """Normalize text for basic pattern matching."""

        if not value:
            return ""

        value = value.lower().strip()
        value = re.sub(r"[^a-z0-9\s]", " ", value)
        value = re.sub(r"\s+", " ", value)

        return value

    # ------------------------------------------------------------------
    # Incident Pattern Detection
    # ------------------------------------------------------------------

    def _group_recurring_incidents(
        self,
        incidents: list[dict],
        minimum_incidents: int,
    ) -> list[list[dict]]:
        """Detect recurring incidents using the pattern detector."""

        return self._pattern_detector.detect_patterns(
            incidents=incidents,
            minimum_incidents=minimum_incidents,
        )

    # ------------------------------------------------------------------
    # ServiceNow Reference Handling
    # ------------------------------------------------------------------

    @staticmethod
    def _get_reference_value(value: object) -> str | None:
        """
        Extract a reference value from ServiceNow response data.

        ServiceNow references can be returned as:
        - A sys_id string.
        - A dictionary containing link and value.
        """

        if isinstance(value, dict):
            value = value.get("value")

        if value is None:
            return None

        return str(value).strip() or None

    @classmethod
    def _get_common_reference(
        cls,
        incidents: list[dict],
        field: str,
    ) -> str | None:
        """
        Return a reference only when all incidents share the same value.

        Handles both string and dictionary reference formats.
        """

        values = [
            cls._get_reference_value(incident.get(field)) for incident in incidents
        ]

        if not values or any(value is None for value in values):
            return None

        unique_values = set(values)

        if len(unique_values) == 1:
            return unique_values.pop()

        return None

    # ------------------------------------------------------------------
    # Problem Candidate Construction
    # ------------------------------------------------------------------

    def _build_problem_candidate(
        self,
        incidents: list[dict],
    ) -> Problem:
        """Build a domain Problem from supporting incidents."""

        first_incident = incidents[0]

        return Problem(
            short_description=first_incident.get("short_description", ""),
            description=(
                f"Recurring incident pattern identified from "
                f"{len(incidents)} supporting incidents."
            ),
            category=self._get_common_reference(
                incidents,
                "category",
            ),
            business_service=self._get_common_reference(
                incidents,
                "business_service",
            ),
            configuration_item=self._get_common_reference(
                incidents,
                "cmdb_ci",
            ),
            supporting_incident_sys_ids=[
                incident["sys_id"] for incident in incidents if incident.get("sys_id")
            ],
        )

    # ------------------------------------------------------------------
    # Duplicate Problem Detection
    # ------------------------------------------------------------------

    def _is_duplicate(
        self,
        candidate: Problem,
        existing_problems: list[dict],
    ) -> bool:
        """Check whether a matching Problem already exists."""

        candidate_description = self._normalize_text(candidate.short_description)

        for existing in existing_problems:
            existing_description = self._normalize_text(
                existing.get("short_description")
            )

            if candidate_description == existing_description:
                logger.info(
                    "Matching existing Problem found: %s",
                    existing.get(
                        "number",
                        existing.get("sys_id"),
                    ),
                )
                return True

        return False

    # ------------------------------------------------------------------
    # Main Analysis Workflow
    # ------------------------------------------------------------------

    def run_analysis(
        self,
        request: ProblemAnalysisRequest | None = None,
    ) -> ProblemAnalysisResponse:
        """Run recurring incident detection and optional RCA."""

        request = request or ProblemAnalysisRequest()

        if not request.dry_run:
            raise ValueError(
                "Live Problem creation is not implemented. "
                "Run the workflow with dry_run=True."
            )

        if request.minimum_incidents < 5:
            raise ValueError("The minimum incident threshold cannot be below 5.")

        logger.info("Starting Problem Management analysis.")

        # 1. Retrieve historical incidents.
        incidents = self._servicenow_service.get_historical_incidents(
            lookback_days=request.lookback_days,
            batch_size=request.batch_size,
        )

        # 2. Retrieve existing Problems.
        existing_problems = self._servicenow_service.get_existing_problems(
            batch_size=request.batch_size,
        )

        # 3. Detect recurring patterns.
        recurring_groups = self._group_recurring_incidents(
            incidents=incidents,
            minimum_incidents=request.minimum_incidents,
        )

        identified_problems: list[Problem] = []
        analyses: list[RCAAnalysis] = []

        # 4. Build candidates and filter duplicates.
        for group in recurring_groups:
            candidate = self._build_problem_candidate(group)

            if self._is_duplicate(candidate, existing_problems):
                continue

            identified_problems.append(candidate)

            # 5. Run RCA only when a provider is injected.
            if self._rca_provider is not None:
                try:
                    analysis = self._rca_provider.analyze(
                        problem=candidate,
                        incidents=group,
                    )
                    analyses.append(analysis)

                except Exception:
                    logger.exception(
                        "RCA analysis failed for pattern: %s",
                        candidate.short_description,
                    )

        logger.info(
            "Problem analysis completed. Candidates: %s, RCA analyses: %s",
            len(identified_problems),
            len(analyses),
        )

        return ProblemAnalysisResponse(
            problems_identified=identified_problems,
            analyses=analyses,
            incidents_analyzed=len(incidents),
            recurring_patterns_found=len(recurring_groups),
            problems_created=0,
            dry_run=True,
            message=(
                "Dry-run completed. No ServiceNow records were created "
                "or updated. RCA provider is "
                f"{'configured' if self._rca_provider else 'not configured'}."
            ),
        )

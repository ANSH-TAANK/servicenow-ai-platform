"""
Problem Management Application Service

Purpose:
- Identify recurring patterns in historical incidents.
- Filter patterns using a minimum incident threshold.
- Screen RCA-validated candidates using advanced duplicate detection.
- Retain only distinct candidates for further human review.
- Provide an injectable RCA provider interface.
- Coordinate intelligent incident pattern detection.

It does not create or update
ServiceNow records.
"""

from typing import Protocol

from app.application.problem.duplicate_detector import (
    DuplicateDecision,
    DuplicateDetectionResult,
    ProblemDuplicateDetector,
)
from app.application.problem.pattern_detector import IncidentPatternDetector
from app.application.problem.requests import ProblemAnalysisRequest
from app.application.problem.responses import ProblemAnalysisResponse
from app.core.logging import get_logger
from app.domain.problem.entities import Problem, RCAAnalysis
from app.domain.problem.enums import AnalysisOutcome, RCAStatus
from app.infrastructure.ai.rca_models import RCAProviderOutput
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


class PatternDetector(Protocol):
    """Interface for interchangeable incident pattern detectors."""

    def detect_patterns(
        self,
        incidents: list[dict],
        minimum_incidents: int = 5,
    ) -> list[list[dict]]:
        """Detect recurring patterns in historical incidents."""
        ...


class DuplicateDetector(Protocol):
    """Interface for interchangeable Problem duplicate detectors."""

    def detect_duplicate(
        self,
        *,
        candidate: Problem,
        analysis: RCAAnalysis,
        supporting_incidents: list[dict],
        existing_problems: list[dict],
    ) -> DuplicateDetectionResult:
        """Screen a validated Problem candidate against existing Problems."""
        ...


class ProblemManagementService:
    """Coordinate incident pattern detection, RCA and duplicate screening."""

    def __init__(
        self,
        servicenow_service: ServiceNowProblemService,
        rca_provider: RCAProvider | None = None,
        pattern_detector: PatternDetector | None = None,
        duplicate_detector: DuplicateDetector | None = None,
    ) -> None:
        self._servicenow_service = servicenow_service
        self._rca_provider = rca_provider
        self._pattern_detector = (
            pattern_detector
            if pattern_detector is not None
            else IncidentPatternDetector()
        )

        self._duplicate_detector: DuplicateDetector = (
            duplicate_detector
            if duplicate_detector is not None
            else ProblemDuplicateDetector()
        )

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
    # Advanced Duplicate Screening
    # ------------------------------------------------------------------

    def _evaluate_duplicate(
        self,
        *,
        candidate: Problem,
        analysis: RCAAnalysis,
        retained_incidents: list[dict],
        existing_problems: list[dict],
    ) -> DuplicateDetectionResult | None:
        """
        Evaluate the rebuilt candidate against existing Problems.

        The detector receives only the RCA-retained supporting incidents.
        An invalid result or comparison failure must not promote a candidate.
        A DISTINCT decision is a screening result, not creation authorization.
        """

        try:
            result = self._duplicate_detector.detect_duplicate(
                candidate=candidate,
                analysis=analysis,
                supporting_incidents=retained_incidents,
                existing_problems=existing_problems,
            )

            if not isinstance(result, DuplicateDetectionResult):
                raise TypeError("Duplicate detector returned an invalid result.")

            if not isinstance(result.decision, DuplicateDecision):
                raise ValueError("Duplicate detector returned an invalid decision.")

            if not isinstance(result.reasons, list) or any(
                not isinstance(reason, str) for reason in result.reasons
            ):
                raise TypeError("Duplicate detector returned invalid reasons.")

        except Exception as exc:
            # Preserve the RCA diagnostics and continue the dry-run, but
            # fail closed for this particular candidate. Do not include raw
            # incident notes or provider responses in the warning.
            logger.warning(
                "Candidate not promoted: duplicate screening failed (%s).",
                type(exc).__name__,
            )
            return None

        logger.info(
            "Duplicate screening: decision=%s, matched_problem=%s, "
            "matched_state=%s, semantic_status=%s, reasons=%s.",
            result.decision.value,
            result.matched_problem_number or result.matched_problem_sys_id,
            result.matched_problem_state,
            result.semantic_status,
            "; ".join(result.reasons),
        )

        return result

    # ------------------------------------------------------------------
    # RCA Evidence Safety Gate
    # ------------------------------------------------------------------

    def _validate_rca_evidence(
        self,
        analysis: RCAAnalysis,
        incidents: list[dict],
        minimum_incidents: int,
    ) -> list[dict] | None:
        """
        Validate RCA output and retain only supporting incidents.

        Structural validation does not establish causal correctness.
        Validated candidates still require causal evidence review.
        """

        # 1. Validate the domain result against existing RCA rules.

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

        # 2. Require a completed root cause analysis.

        if validated_output.status != RCAStatus.COMPLETED:
            logger.info("RCA candidate rejected: analysis is not completed.")
            return None

        if validated_output.outcome != AnalysisOutcome.ROOT_CAUSE_IDENTIFIED:
            logger.info(
                "RCA candidate rejected: common root cause " "has not been identified."
            )
            return None

        # 3. Build a lookup of original candidate incidents.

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

        # 4. Validate supporting incident identifiers.

        evidence_ids = validated_output.evidence_incident_sys_ids

        unknown_ids = set(evidence_ids) - set(incident_lookup)

        if unknown_ids:
            logger.warning(
                "RCA candidate rejected: evidence contains "
                "unknown incident identifiers."
            )
            return None

        # 5. Enforce the minimum supporting incident threshold.

        if len(evidence_ids) < minimum_incidents:
            logger.info(
                "RCA candidate rejected: %s supporting incidents "
                "found, but %s required.",
                len(evidence_ids),
                minimum_incidents,
            )
            return None

        # 6. Retain only incidents selected as supporting evidence.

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

        return retained_incidents

    # ------------------------------------------------------------------
    # Main Analysis Workflow
    # ------------------------------------------------------------------

    def run_analysis(
        self,
        request: ProblemAnalysisRequest | None = None,
    ) -> ProblemAnalysisResponse:
        """Run recurring incident detection, RCA and duplicate screening."""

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

        duplicate_count = 0
        review_count = 0
        screening_failure_count = 0

        # 4. Build initial candidates.

        for group in recurring_groups:

            candidate = self._build_problem_candidate(group)

            # 5. Require an RCA provider.

            if self._rca_provider is None:
                logger.info(
                    "Candidate not promoted: RCA provider " "is not configured."
                )
                continue

            # 6. Perform RCA.

            try:
                analysis = self._rca_provider.analyze(
                    problem=candidate,
                    incidents=group,
                )

            except Exception:
                logger.exception(
                    "RCA analysis failed for pattern: %s",
                    candidate.short_description,
                )
                continue

            # Preserve RCA results for dry-run diagnostics.

            analyses.append(analysis)

            # 7. Apply the RCA evidence safety gate.

            retained_incidents = self._validate_rca_evidence(
                analysis=analysis,
                incidents=group,
                minimum_incidents=request.minimum_incidents,
            )

            if retained_incidents is None:
                continue

            # 8. Rebuild the candidate using retained evidence.

            validated_candidate = self._build_problem_candidate(
                retained_incidents,
            )

            # 9. Screen the rebuilt candidate against existing Problems.
            # Use validated supporting evidence, not the original cluster.
            duplicate_result = self._evaluate_duplicate(
                candidate=validated_candidate,
                analysis=analysis,
                retained_incidents=retained_incidents,
                existing_problems=existing_problems,
            )

            if duplicate_result is None:
                screening_failure_count += 1
                continue

            if duplicate_result.decision is DuplicateDecision.DUPLICATE:
                duplicate_count += 1
                continue

            if duplicate_result.decision is DuplicateDecision.REQUIRES_REVIEW:
                review_count += 1
                continue

            # Explicit allow-list: only DISTINCT may proceed.
            if duplicate_result.decision is not DuplicateDecision.DISTINCT:
                screening_failure_count += 1
                continue

            # 10. Retain structurally valid, distinct dry-run candidates.
            # This does not confirm a root cause or authorize creation.
            identified_problems.append(validated_candidate)

        logger.info(
            "Problem analysis completed. Candidates: %s, RCA analyses: %s, "
            "Duplicates: %s, Duplicate review required: %s, "
            "Duplicate screening failures: %s.",
            len(identified_problems),
            len(analyses),
            duplicate_count,
            review_count,
            screening_failure_count,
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
                f"{'configured' if self._rca_provider else 'not configured'}. "
                f"Duplicate screening: {len(identified_problems)} distinct, "
                f"{duplicate_count} duplicate, {review_count} require review, "
                f"{screening_failure_count} failed. "
                "Distinct candidates still require causal evidence review."
            ),
        )

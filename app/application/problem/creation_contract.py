"""
Problem Creation Contract

Purpose:
- Represent a validated Problem creation candidate.
- Bind Problem details to its exact RCA evidence.
- Enforce ServiceNow field constraints.
- Preserve an immutable candidate snapshot for human review.
- Detect changes to supporting incident evidence.

This module does not:
- Authorize Problem creation.
- Persist approval decisions.
- Create or update ServiceNow records.
"""

import hashlib
import json
import re
from dataclasses import dataclass

from app.application.problem.duplicate_review import DuplicateReviewEvidence
from app.application.problem.rca_evidence import validate_rca_evidence
from app.domain.problem.entities import Problem, RCAAnalysis
from app.domain.problem.enums import AnalysisOutcome, RCAStatus

# ============================================================
# ServiceNow Field Constraints
# ============================================================


SHORT_DESCRIPTION_MAX_LENGTH = 160
DESCRIPTION_MAX_LENGTH = 4000
CATEGORY_MAX_LENGTH = 40
HTML_FIELD_MAX_LENGTH = 65536

SYS_ID_PATTERN = re.compile(r"[0-9a-f]{32}")


# ============================================================
# Immutable Problem Creation Snapshot
# ============================================================


@dataclass(frozen=True, slots=True)
class ProblemCreationSnapshot:
    """
    Immutable snapshot of a Problem candidate and its RCA.

    A snapshot represents a candidate eligible for review.
    It does not represent approval or creation authorization.
    """

    short_description: str
    description: str

    root_cause: str
    cause_notes: str
    confidence: float

    supporting_incident_sys_ids: tuple[str, ...]
    minimum_incidents: int

    evidence_fingerprint: str

    category: str | None = None
    business_service: str | None = None
    configuration_item: str | None = None

    workaround: str | None = None
    fix_recommendation: str | None = None
    duplicate_review: DuplicateReviewEvidence | None = None

    # --------------------------------------------------------
    # Domain Entity Reconstruction
    # --------------------------------------------------------

    def to_problem(self) -> Problem:
        """Reconstruct an independent domain Problem."""

        return Problem(
            short_description=self.short_description,
            description=self.description,
            category=self.category,
            business_service=self.business_service,
            configuration_item=self.configuration_item,
            supporting_incident_sys_ids=list(self.supporting_incident_sys_ids),
        )

    def to_rca_analysis(self) -> RCAAnalysis:
        """Reconstruct the structurally validated RCA."""

        return RCAAnalysis(
            status=RCAStatus.COMPLETED,
            outcome=AnalysisOutcome.ROOT_CAUSE_IDENTIFIED,
            root_cause=self.root_cause,
            cause_notes=self.cause_notes,
            workaround=self.workaround,
            fix_recommendation=self.fix_recommendation,
            confidence=self.confidence,
            evidence_incident_sys_ids=list(self.supporting_incident_sys_ids),
        )


# ============================================================
# Creation Contract Validator
# ============================================================


class ProblemCreationContract:
    """Build validated, immutable Problem creation snapshots."""

    # --------------------------------------------------------
    # Text Validation
    # --------------------------------------------------------

    @staticmethod
    def _validate_required_text(
        value: object,
        field: str,
        max_length: int,
    ) -> str:
        """Validate a required text field."""

        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} must be a non-empty string.")

        normalized = value.strip()

        if len(normalized) > max_length:
            raise ValueError(f"{field} cannot exceed {max_length} characters.")

        return normalized

    @classmethod
    def _validate_optional_text(
        cls,
        value: object,
        field: str,
        max_length: int,
    ) -> str | None:
        """Validate an optional text field."""

        if value is None:
            return None

        return cls._validate_required_text(
            value=value,
            field=field,
            max_length=max_length,
        )

    # --------------------------------------------------------
    # ServiceNow Identifier Validation
    # --------------------------------------------------------

    @staticmethod
    def _validate_sys_id(
        value: object,
        field: str,
    ) -> str:
        """Require a canonical ServiceNow identifier."""

        if not isinstance(value, str) or SYS_ID_PATTERN.fullmatch(value) is None:
            raise ValueError(
                f"{field} must be a valid lowercase "
                "32-character hexadecimal ServiceNow sys_id."
            )

        return value

    @classmethod
    def _validate_optional_reference(
        cls,
        value: object,
        field: str,
    ) -> str | None:
        """Validate an optional ServiceNow reference."""

        if value is None:
            return None

        return cls._validate_sys_id(
            value=value,
            field=field,
        )

    @classmethod
    def _validate_incident_ids(
        cls,
        incident_ids: list[str],
    ) -> tuple[str, ...]:
        """Validate unique supporting incident identifiers."""

        if not isinstance(incident_ids, list):
            raise ValueError("Supporting incident identifiers must be a list.")

        validated_ids = [
            cls._validate_sys_id(
                value=incident_id,
                field="Supporting incident identifier",
            )
            for incident_id in incident_ids
        ]

        if len(set(validated_ids)) != len(validated_ids):
            raise ValueError("Supporting incident identifiers must be unique.")

        return tuple(sorted(validated_ids))

    # --------------------------------------------------------
    # Evidence Fingerprint
    # --------------------------------------------------------

    @classmethod
    def build_evidence_fingerprint(
        cls,
        incidents: list[dict],
    ) -> str:
        """
        Generate a deterministic fingerprint of incident evidence.

        Identical incident content produces the same fingerprint
        regardless of incident ordering or dictionary key ordering.
        """

        if not isinstance(incidents, list):
            raise ValueError("Supporting incidents must be a list.")

        incident_lookup: dict[str, dict] = {}

        for incident in incidents:

            if not isinstance(incident, dict):
                raise ValueError("Supporting incident must be a dictionary.")

            incident_id = cls._validate_sys_id(
                value=incident.get("sys_id"),
                field="Incident identifier",
            )

            if incident_id in incident_lookup:
                raise ValueError("Duplicate supporting incident records.")

            incident_lookup[incident_id] = incident

        ordered_incidents = [
            incident_lookup[incident_id] for incident_id in sorted(incident_lookup)
        ]

        try:
            serialized = json.dumps(
                ordered_incidents,
                sort_keys=True,
                ensure_ascii=False,
                allow_nan=False,
                separators=(",", ":"),
            )

        except (TypeError, ValueError) as exc:
            raise ValueError("Supporting incident evidence is not valid JSON.") from exc

        return hashlib.sha256(serialized.encode("utf-8")).hexdigest()

    # --------------------------------------------------------
    # Creation Snapshot Construction
    # --------------------------------------------------------

    @classmethod
    def build_snapshot(
        cls,
        *,
        candidate: Problem,
        analysis: RCAAnalysis,
        supporting_incidents: list[dict],
        minimum_incidents: int = 5,
        duplicate_review: DuplicateReviewEvidence | None = None,
    ) -> ProblemCreationSnapshot:
        """
        Build an immutable, structurally validated candidate.

        Inputs must originate from the server-side analysis
        workflow, not from untrusted client approval fields.
        """

        if not isinstance(candidate, Problem):
            raise ValueError("Invalid Problem candidate.")

        if not isinstance(analysis, RCAAnalysis):
            raise ValueError("Invalid RCA analysis.")

        # 1. Reject candidates already associated with
        # an existing ServiceNow Problem.

        if (
            candidate.servicenow_sys_id is not None
            or candidate.servicenow_number is not None
        ):
            raise ValueError("Candidate already represents a ServiceNow Problem.")

        # 2. Validate Problem field constraints.

        short_description = cls._validate_required_text(
            value=candidate.short_description,
            field="Problem short description",
            max_length=SHORT_DESCRIPTION_MAX_LENGTH,
        )

        description = cls._validate_required_text(
            value=candidate.description,
            field="Problem description",
            max_length=DESCRIPTION_MAX_LENGTH,
        )

        category = cls._validate_optional_text(
            value=candidate.category,
            field="Problem category",
            max_length=CATEGORY_MAX_LENGTH,
        )

        business_service = cls._validate_optional_reference(
            value=candidate.business_service,
            field="Business service",
        )

        configuration_item = cls._validate_optional_reference(
            value=candidate.configuration_item,
            field="Configuration item",
        )

        # 3. Validate candidate incident identifiers.

        candidate_incident_ids = cls._validate_incident_ids(
            candidate.supporting_incident_sys_ids
        )

        # Validate source record structure and capture
        # a content-based evidence fingerprint.

        evidence_fingerprint = cls.build_evidence_fingerprint(supporting_incidents)

        source_incident_ids = cls._validate_incident_ids(
            [incident["sys_id"] for incident in supporting_incidents]
        )

        if candidate_incident_ids != source_incident_ids:
            raise ValueError(
                "Candidate incident identifiers do not match "
                "the supplied supporting incident records."
            )

        # 4. Reuse shared RCA evidence validation.

        validated = validate_rca_evidence(
            analysis=analysis,
            incidents=supporting_incidents,
            minimum_incidents=minimum_incidents,
        )

        if validated is None:
            raise ValueError("Candidate RCA evidence failed validation.")

        output = validated.output

        # 5. Require an exact match between the candidate
        # evidence and the validated RCA evidence.

        rca_incident_ids = cls._validate_incident_ids(output.evidence_incident_sys_ids)

        if candidate_incident_ids != rca_incident_ids:
            raise ValueError(
                "Candidate supporting incidents do not match "
                "the validated RCA evidence."
            )

        # 6. Validate RCA text fields.

        root_cause = cls._validate_required_text(
            value=output.root_cause,
            field="Root cause",
            max_length=HTML_FIELD_MAX_LENGTH,
        )

        cause_notes = cls._validate_required_text(
            value=output.cause_notes,
            field="Cause notes",
            max_length=HTML_FIELD_MAX_LENGTH,
        )

        workaround = cls._validate_optional_text(
            value=output.workaround,
            field="Workaround",
            max_length=HTML_FIELD_MAX_LENGTH,
        )

        fix_recommendation = cls._validate_optional_text(
            value=output.fix_recommendation,
            field="Fix recommendation",
            max_length=HTML_FIELD_MAX_LENGTH,
        )

        # 7. Bind any residual duplicate review to this exact evidence.
        if duplicate_review is not None:
            if not isinstance(duplicate_review, DuplicateReviewEvidence):
                raise ValueError("Invalid duplicate review evidence.")
            for incident in supporting_incidents:
                reference = incident.get("problem_id")
                if isinstance(reference, dict):
                    if "value" not in reference:
                        raise ValueError("Malformed existing Problem reference.")
                    reference = reference["value"]
                if reference is not None and (
                    not isinstance(reference, str) or reference.strip()
                ):
                    raise ValueError("Duplicate review cannot override an existing Problem link.")

        # 8. Construct an immutable review candidate.

        return ProblemCreationSnapshot(
            short_description=short_description,
            description=description,
            category=category,
            business_service=business_service,
            configuration_item=configuration_item,
            root_cause=root_cause,
            cause_notes=cause_notes,
            workaround=workaround,
            fix_recommendation=fix_recommendation,
            confidence=output.confidence,
            supporting_incident_sys_ids=candidate_incident_ids,
            minimum_incidents=minimum_incidents,
            evidence_fingerprint=evidence_fingerprint,
            duplicate_review=duplicate_review,
        )

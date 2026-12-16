"""
RCA Response Models

Purpose:
- Validate structured RCA provider responses.
- Enforce status and outcome consistency.
- Validate supporting incident evidence.
- Prevent unsupported or fabricated evidence identifiers.
- Reject generic root cause placeholders.
"""

import json
from typing import Any

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    field_validator,
    model_validator,
)

from app.domain.problem.entities import RCAAnalysis
from app.domain.problem.enums import AnalysisOutcome, RCAStatus
from app.exceptions.ai import AIResponseParsingError

# ============================================================
# RCA Provider Output
# ============================================================


class RCAProviderOutput(BaseModel):
    """Validates structured RCA output returned by an AI provider."""

    model_config = ConfigDict(extra="ignore")

    status: RCAStatus
    outcome: AnalysisOutcome

    root_cause: str | None = None
    cause_notes: str | None = None
    workaround: str | None = None
    fix_recommendation: str | None = None

    confidence: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        allow_inf_nan=False,
    )

    evidence_incident_sys_ids: list[str] = Field(
        default_factory=list,
    )

    # --------------------------------------------------------
    # Text Field Validation
    # --------------------------------------------------------

    @field_validator(
        "root_cause",
        "cause_notes",
        "workaround",
        "fix_recommendation",
        mode="after",
    )
    @classmethod
    def normalize_optional_text(
        cls,
        value: str | None,
    ) -> str | None:

        if value is None:
            return None

        normalized = value.strip()

        return normalized or None

    # --------------------------------------------------------
    # Root Cause Placeholder Validation
    # --------------------------------------------------------

    @field_validator("root_cause", mode="after")
    @classmethod
    def validate_root_cause(
        cls,
        value: str | None,
    ) -> str | None:
        """Reject generic or meaningless root cause placeholders."""

        if value is None:
            return None

        placeholders = {
            "identified root cause",
            "identified root cause or null",
            "root cause",
            "root cause identified",
            "unknown",
            "unknown root cause",
            "not identified",
            "not available",
            "insufficient evidence",
            "none",
            "null",
            "n/a",
            "tbd",
        }

        normalized = " ".join(value.casefold().split()).rstrip(".!?").strip()

        if normalized in placeholders:
            raise ValueError(
                "Root cause must contain a meaningful "
                "causal explanation, not a placeholder."
            )

        return value

    # --------------------------------------------------------
    # Confidence Validation
    # --------------------------------------------------------

    @field_validator("confidence", mode="before")
    @classmethod
    def validate_confidence(
        cls,
        value: Any,
    ) -> Any:

        if isinstance(value, bool):
            raise ValueError("Confidence must be a numeric value, not a boolean.")

        return value

    # --------------------------------------------------------
    # Evidence ID Validation
    # --------------------------------------------------------

    @field_validator(
        "evidence_incident_sys_ids",
        mode="after",
    )
    @classmethod
    def validate_evidence_ids(
        cls,
        evidence_ids: list[str],
    ) -> list[str]:

        seen_ids: set[str] = set()

        for incident_id in evidence_ids:

            if not incident_id.strip():
                raise ValueError("Evidence incident IDs cannot be empty.")

            if incident_id != incident_id.strip():
                raise ValueError(
                    "Evidence incident IDs cannot contain "
                    "leading or trailing whitespace."
                )

            if incident_id in seen_ids:
                raise ValueError("Duplicate evidence incident IDs are not allowed.")

            seen_ids.add(incident_id)

        return evidence_ids

    # --------------------------------------------------------
    # Status and Outcome Validation
    # --------------------------------------------------------

    @model_validator(mode="after")
    def validate_outcome(self):

        positive_outcomes = {
            AnalysisOutcome.ROOT_CAUSE_IDENTIFIED,
            AnalysisOutcome.WORKAROUND_IDENTIFIED,
        }

        inconclusive_outcomes = {
            AnalysisOutcome.INSUFFICIENT_EVIDENCE,
            AnalysisOutcome.NO_RECURRING_PATTERN,
        }

        # A provider response represents a finished analysis.

        if self.status not in {
            RCAStatus.COMPLETED,
            RCAStatus.INCONCLUSIVE,
        }:
            raise ValueError(
                "A finished RCA response must have completed " "or inconclusive status."
            )

        # Positive outcomes require completed status
        # and at least one supporting incident.

        if self.outcome in positive_outcomes:

            if self.status != RCAStatus.COMPLETED:
                raise ValueError("Positive RCA outcomes require completed status.")

            if not self.evidence_incident_sys_ids:
                raise ValueError(
                    "Positive RCA outcomes require supporting " "incident evidence."
                )

        # Inconclusive outcomes require inconclusive status.

        if self.outcome in inconclusive_outcomes:

            if self.status != RCAStatus.INCONCLUSIVE:
                raise ValueError(
                    "Insufficient evidence or no recurring pattern "
                    "requires inconclusive status."
                )

        # A root cause must exist for root-cause identification.

        if self.outcome == AnalysisOutcome.ROOT_CAUSE_IDENTIFIED:

            if not self.root_cause:
                raise ValueError(
                    "root_cause is required when a root cause " "is identified."
                )

            if not self.cause_notes:
                raise ValueError(
                    "cause_notes are required when a root cause " "is identified."
                )

        # A workaround must exist for workaround identification.

        if self.outcome == AnalysisOutcome.WORKAROUND_IDENTIFIED:

            if not self.workaround:
                raise ValueError(
                    "workaround is required when a workaround " "is identified."
                )

        # Other outcomes cannot claim an identified root cause.

        if (
            self.outcome != AnalysisOutcome.ROOT_CAUSE_IDENTIFIED
            and self.root_cause is not None
        ):
            raise ValueError(
                "root_cause must be null when a common root cause "
                "has not been identified."
            )

        return self


# ============================================================
# RCA Response Parser
# ============================================================


def parse_rca_response(
    response_text: str,
    valid_incident_sys_ids: set[str],
) -> RCAAnalysis:
    """Parse and validate an AI-generated RCA response."""

    try:

        if not isinstance(response_text, str):
            raise ValueError("RCA response must be a string.")

        cleaned_text = response_text.strip()

        if not cleaned_text:
            raise ValueError("RCA response cannot be empty.")

        # Remove optional Markdown JSON fences.

        if cleaned_text.startswith("```"):

            lines = cleaned_text.splitlines()

            if lines and lines[0].startswith("```"):
                lines = lines[1:]

            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]

            cleaned_text = "\n".join(lines).strip()

        # Parse structured JSON.

        data: Any = json.loads(cleaned_text)

        output = RCAProviderOutput.model_validate(data)

        # Never accept incident IDs that were not part
        # of the original candidate incident group.

        unknown_ids = set(output.evidence_incident_sys_ids) - valid_incident_sys_ids

        if unknown_ids:
            raise ValueError(
                "AI returned incident IDs that were not "
                "part of the supplied evidence."
            )

        # Convert validated provider output into
        # the existing domain entity.

        return RCAAnalysis(
            status=output.status,
            outcome=output.outcome,
            root_cause=output.root_cause,
            cause_notes=output.cause_notes,
            workaround=output.workaround,
            fix_recommendation=output.fix_recommendation,
            confidence=output.confidence,
            evidence_incident_sys_ids=(output.evidence_incident_sys_ids),
        )

    except ValidationError as exc:

        # Avoid exposing raw provider output or historical
        # incident evidence in exception messages.

        raise AIResponseParsingError(
            "RCA response failed structured validation."
        ) from exc

    except (json.JSONDecodeError, ValueError) as exc:

        raise AIResponseParsingError(
            "RCA response contains invalid JSON or evidence."
        ) from exc

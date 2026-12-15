import json
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from app.domain.problem.entities import RCAAnalysis
from app.domain.problem.enums import AnalysisOutcome, RCAStatus
from app.exceptions.ai import AIResponseParsingError


class RCAProviderOutput(BaseModel):
    """Validates structured RCA output returned by an AI provider."""

    model_config = ConfigDict(extra="ignore")

    status: RCAStatus
    outcome: AnalysisOutcome

    root_cause: str | None = None
    cause_notes: str | None = None
    workaround: str | None = None
    fix_recommendation: str | None = None

    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    evidence_incident_sys_ids: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_outcome(self):
        if (
            self.outcome == AnalysisOutcome.ROOT_CAUSE_IDENTIFIED
            and not self.root_cause
        ):
            raise ValueError("root_cause is required when a root cause is identified")

        if (
            self.outcome == AnalysisOutcome.WORKAROUND_IDENTIFIED
            and not self.workaround
        ):
            raise ValueError("workaround is required when a workaround is identified")

        return self


def parse_rca_response(
    response_text: str,
    valid_incident_sys_ids: set[str],
) -> RCAAnalysis:
    """Parse and validate an AI-generated RCA response."""

    try:
        cleaned_text = response_text.strip()

        # Remove optional Markdown JSON fences.
        if cleaned_text.startswith("```"):
            lines = cleaned_text.splitlines()

            if lines and lines[0].startswith("```"):
                lines = lines[1:]

            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]

            cleaned_text = "\n".join(lines).strip()

        data: Any = json.loads(cleaned_text)

        output = RCAProviderOutput.model_validate(data)

        # Never accept incident IDs that were not part of the input.
        unknown_ids = set(output.evidence_incident_sys_ids) - valid_incident_sys_ids

        if unknown_ids:
            raise ValueError(f"AI returned unknown incident IDs: {unknown_ids}")

        return RCAAnalysis(
            status=output.status,
            outcome=output.outcome,
            root_cause=output.root_cause,
            cause_notes=output.cause_notes,
            workaround=output.workaround,
            fix_recommendation=output.fix_recommendation,
            confidence=output.confidence,
            evidence_incident_sys_ids=output.evidence_incident_sys_ids,
        )

    except (json.JSONDecodeError, ValidationError, ValueError) as exc:
        raise AIResponseParsingError(f"Failed to parse RCA response: {exc}") from exc

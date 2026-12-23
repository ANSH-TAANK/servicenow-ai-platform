"""
Incident Causal Evidence Contract

Purpose:
- Represent structured causal evidence extracted from incidents.
- Validate incident identity and evidence provenance.
- Reject unsupported or malformed extraction responses.
- Preserve insufficient-evidence outcomes.
- Prevent fabricated supporting quotations.

This module DOES NOT:
- Call external AI providers.
- Confirm root causes.
- Perform clustering.
- Authorize Problem creation.
"""

import json
import re
from dataclasses import dataclass
from enum import Enum

# ============================================================
# Causal Evidence Status
# ============================================================


class CausalEvidenceStatus(str, Enum):

    EXPLICIT_CAUSE = "explicit_cause"

    INSUFFICIENT_EVIDENCE = "insufficient_evidence"


# ============================================================
# Source Evidence
# ============================================================


@dataclass(frozen=True, slots=True)
class CausalEvidenceQuote:

    field: str

    quote: str


# ============================================================
# Incident Causal Evidence
# ============================================================


@dataclass(frozen=True, slots=True)
class IncidentCausalEvidence:

    incident_sys_id: str

    status: CausalEvidenceStatus

    cause_statement: str | None

    cause_signature: str | None

    cause_evidence: tuple[CausalEvidenceQuote, ...]

    resolution_action: str | None

    resolution_evidence: tuple[CausalEvidenceQuote, ...]

    @property
    def has_explicit_cause(self) -> bool:

        return self.status == CausalEvidenceStatus.EXPLICIT_CAUSE


# ============================================================
# Causal Evidence Contract
# ============================================================


class CausalEvidenceContract:
    """
    Validate structured extraction results against the
    original incident records.

    Validation establishes structural integrity and quote
    provenance, not the truth of causal conclusions.
    """

    MAX_STATEMENT_LENGTH = 500

    MAX_SIGNATURE_LENGTH = 200

    MAX_QUOTE_LENGTH = 1000

    MAX_QUOTES = 3

    ALLOWED_CAUSE_FIELDS = frozenset(
        {
            "short_description",
            "description",
            "close_notes",
        }
    )

    ALLOWED_RESOLUTION_FIELDS = frozenset(
        {
            "close_notes",
        }
    )

    REQUIRED_FIELDS = frozenset(
        {
            "incident_sys_id",
            "status",
            "cause_statement",
            "cause_signature",
            "cause_evidence",
            "resolution_action",
            "resolution_evidence",
        }
    )

    # ========================================================
    # JSON Validation
    # ========================================================

    @staticmethod
    def _reject_duplicate_keys(
        pairs: list[tuple[str, object]],
    ) -> dict[str, object]:

        result: dict[str, object] = {}

        for key, value in pairs:

            if key in result:
                raise ValueError(f"Duplicate JSON field: {key}")

            result[key] = value

        return result

    # ========================================================
    # Incident Identifier Validation
    # ========================================================

    @staticmethod
    def _validate_sys_id(
        value: object,
    ) -> str:

        if (
            not isinstance(value, str)
            or re.fullmatch(
                r"[0-9a-f]{32}",
                value,
            )
            is None
        ):
            raise ValueError("Invalid incident sys_id.")

        return value

    # ========================================================
    # Optional Text Validation
    # ========================================================

    @staticmethod
    def _optional_text(
        value: object,
        *,
        field: str,
        max_length: int,
    ) -> str | None:

        if value is None:
            return None

        if not isinstance(value, str):
            raise ValueError(f"{field} must be a string or null.")

        value = value.strip()

        if not value:
            raise ValueError(f"{field} cannot be empty.")

        if len(value) > max_length:
            raise ValueError(f"{field} exceeds maximum length.")

        return value

    # ========================================================
    # Evidence Quote Validation
    # ========================================================

    @classmethod
    def _validate_quotes(
        cls,
        *,
        values: object,
        incident: dict,
        allowed_fields: frozenset[str],
    ) -> tuple[CausalEvidenceQuote, ...]:

        if not isinstance(values, list):
            raise ValueError("Evidence quotes must be a list.")

        if len(values) > cls.MAX_QUOTES:
            raise ValueError("Too many evidence quotes.")

        quotes = []

        seen: set[tuple[str, str]] = set()

        for item in values:

            if not isinstance(item, dict) or set(item) != {"field", "quote"}:
                raise ValueError("Invalid evidence quote structure.")

            field = item["field"]

            quote = item["quote"]

            if not isinstance(field, str) or field not in allowed_fields:
                raise ValueError("Unsupported evidence source field.")

            if (
                not isinstance(quote, str)
                or not quote.strip()
                or len(quote) > cls.MAX_QUOTE_LENGTH
            ):
                raise ValueError("Invalid evidence quote.")

            source = incident.get(field)

            if not isinstance(source, str) or quote not in source:
                raise ValueError(
                    "Evidence quote does not exist " "in the original incident."
                )

            key = (field, quote)

            if key in seen:
                raise ValueError("Duplicate evidence quote.")

            seen.add(key)

            quotes.append(
                CausalEvidenceQuote(
                    field=field,
                    quote=quote,
                )
            )

        return tuple(quotes)

    # ========================================================
    # Individual Extraction Validation
    # ========================================================

    @classmethod
    def _validate_extraction(
        cls,
        *,
        data: dict,
        incident: dict,
    ) -> IncidentCausalEvidence:

        if set(data) != cls.REQUIRED_FIELDS:
            raise ValueError("Invalid causal evidence response fields.")

        incident_sys_id = cls._validate_sys_id(data["incident_sys_id"])

        if incident_sys_id != incident["sys_id"]:
            raise ValueError("Incident identity mismatch.")

        try:

            status = CausalEvidenceStatus(data["status"])

        except (TypeError, ValueError) as exc:

            raise ValueError("Invalid causal evidence status.") from exc

        cause_statement = cls._optional_text(
            data["cause_statement"],
            field="cause_statement",
            max_length=cls.MAX_STATEMENT_LENGTH,
        )

        cause_signature = cls._optional_text(
            data["cause_signature"],
            field="cause_signature",
            max_length=cls.MAX_SIGNATURE_LENGTH,
        )

        resolution_action = cls._optional_text(
            data["resolution_action"],
            field="resolution_action",
            max_length=cls.MAX_STATEMENT_LENGTH,
        )

        cause_evidence = cls._validate_quotes(
            values=data["cause_evidence"],
            incident=incident,
            allowed_fields=cls.ALLOWED_CAUSE_FIELDS,
        )

        resolution_evidence = cls._validate_quotes(
            values=data["resolution_evidence"],
            incident=incident,
            allowed_fields=cls.ALLOWED_RESOLUTION_FIELDS,
        )

        # ----------------------------------------------------
        # Explicit causal evidence
        # ----------------------------------------------------

        if status == CausalEvidenceStatus.EXPLICIT_CAUSE:

            if not (cause_statement and cause_signature and cause_evidence):
                raise ValueError(
                    "Explicit cause requires a statement, "
                    "signature and supporting evidence."
                )

        # ----------------------------------------------------
        # Insufficient causal evidence
        # ----------------------------------------------------

        else:

            if (
                cause_statement is not None
                or cause_signature is not None
                or cause_evidence
            ):
                raise ValueError(
                    "Insufficient evidence must not contain " "an asserted cause."
                )

        # ----------------------------------------------------
        # Resolution evidence consistency
        # ----------------------------------------------------

        if resolution_action is not None and not resolution_evidence:
            raise ValueError("Resolution action requires " "supporting evidence.")

        if resolution_action is None and resolution_evidence:
            raise ValueError("Resolution evidence requires " "a resolution action.")

        return IncidentCausalEvidence(
            incident_sys_id=incident_sys_id,
            status=status,
            cause_statement=cause_statement,
            cause_signature=cause_signature,
            cause_evidence=cause_evidence,
            resolution_action=resolution_action,
            resolution_evidence=resolution_evidence,
        )

    # ========================================================
    # Public Batch Response Validation
    # ========================================================

    @classmethod
    def parse_response(
        cls,
        *,
        response_text: str,
        incidents: list[dict],
    ) -> tuple[IncidentCausalEvidence, ...]:
        """
        Parse and validate an extraction batch.

        Exactly one result must be returned for each
        submitted incident.
        """

        if not incidents:
            raise ValueError("At least one incident is required.")

        incidents_by_id = {}

        for incident in incidents:

            if not isinstance(incident, dict):
                raise ValueError("Invalid incident record.")

            incident_id = cls._validate_sys_id(incident.get("sys_id"))

            if incident_id in incidents_by_id:
                raise ValueError("Duplicate source incident identifier.")

            incidents_by_id[incident_id] = incident

        if not isinstance(response_text, str) or not response_text.strip():
            raise ValueError("Empty causal evidence response.")

        try:

            payload = json.loads(
                response_text,
                object_pairs_hook=(cls._reject_duplicate_keys),
            )

        except json.JSONDecodeError as exc:

            raise ValueError("Invalid causal evidence JSON.") from exc

        if (
            not isinstance(payload, dict)
            or set(payload) != {"incidents"}
            or not isinstance(
                payload["incidents"],
                list,
            )
        ):
            raise ValueError("Invalid causal evidence response structure.")

        results = {}

        for item in payload["incidents"]:

            if not isinstance(item, dict):
                raise ValueError("Invalid causal evidence item.")

            incident_id = cls._validate_sys_id(item.get("incident_sys_id"))

            if incident_id not in incidents_by_id:
                raise ValueError("Unknown incident identifier.")

            if incident_id in results:
                raise ValueError("Duplicate extracted incident.")

            results[incident_id] = cls._validate_extraction(
                data=item,
                incident=incidents_by_id[incident_id],
            )

        if set(results) != set(incidents_by_id):
            raise ValueError("Missing causal evidence results.")

        # Preserve original incident ordering.

        return tuple(results[incident_id] for incident_id in incidents_by_id)

"""Controlled ServiceNow Problem writes.

The application execution service must authorize and atomically claim an
approved candidate before invoking create_problem. This adapter does not
perform authorization, change database state, retry a POST, or link incidents.

A visible correlation ID is not a remote uniqueness constraint. A failed
or interrupted POST requires read-only reconciliation, never another POST
based solely on an empty correlation lookup.
"""

import re
from dataclasses import dataclass
from html import escape
from html.parser import HTMLParser
from uuid import UUID

from app.application.problem.creation_contract import (
    CATEGORY_MAX_LENGTH,
    DESCRIPTION_MAX_LENGTH,
    HTML_FIELD_MAX_LENGTH,
    SHORT_DESCRIPTION_MAX_LENGTH,
    ProblemCreationSnapshot,
)
from app.domain.problem.enums import ProblemState
from app.infrastructure.servicenow.client import ServiceNowClient
from app.infrastructure.servicenow.endpoints import PROBLEM


class ProblemWriteVerificationError(RuntimeError):
    """The remote Problem identity or approved content could not be verified."""


class ProblemCreationUncertainError(ProblemWriteVerificationError):
    """A remote write may have succeeded; do not send a second create request."""


@dataclass(frozen=True, slots=True)
class ServiceNowProblemReference:
    """Verified remote identity associated with a candidate's execution key."""

    sys_id: str
    number: str
    correlation_id: str


class _SafeHTMLText(HTMLParser):
    """Accept only plain text and benign line/paragraph wrappers."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag not in {"p", "div", "br"} or attrs:
            raise ProblemWriteVerificationError("Unexpected Problem HTML content.")
        self.parts.append(" ")

    def handle_endtag(self, tag: str) -> None:
        if tag not in {"p", "div", "br"}:
            raise ProblemWriteVerificationError("Unexpected Problem HTML content.")
        self.parts.append(" ")

    def handle_data(self, data: str) -> None:
        self.parts.append(data)

    def handle_comment(self, data: str) -> None:
        raise ProblemWriteVerificationError("Unexpected Problem HTML content.")

    def handle_decl(self, decl: str) -> None:
        raise ProblemWriteVerificationError("Unexpected Problem HTML content.")

    def handle_pi(self, data: str) -> None:
        raise ProblemWriteVerificationError("Unexpected Problem HTML content.")

    @classmethod
    def text(cls, value: str) -> str:
        parser = cls()
        parser.feed(value)
        parser.close()
        return " ".join("".join(parser.parts).split())


class ServiceNowProblemWriteService:
    """Create a native Problem from a server-approved snapshot, without retries."""

    _FIELDS = (
        "sys_id,number,correlation_id,short_description,description,"
        "cause_notes,workaround,fix_notes,category,business_service,cmdb_ci,state"
    )
    _HTML_FIELDS = frozenset({"cause_notes", "workaround", "fix_notes"})
    _REFERENCE_FIELDS = frozenset({"business_service", "cmdb_ci"})

    def __init__(self, client: ServiceNowClient) -> None:
        self._client = client

    @staticmethod
    def _sys_id(value: object) -> str:
        if not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{32}", value) is None:
            raise ValueError("Invalid ServiceNow sys_id.")
        return value

    @staticmethod
    def _correlation_id(idempotency_key: UUID) -> str:
        if not isinstance(idempotency_key, UUID) or idempotency_key.int == 0:
            raise ValueError("A nonzero persisted UUID execution key is required.")
        return str(idempotency_key)

    @staticmethod
    def _required_text(value: object, limit: int) -> str:
        if not isinstance(value, str) or not value.strip() or len(value) > limit:
            raise ValueError("Invalid approved Problem text.")
        return value.strip()

    @classmethod
    def _html_text(cls, value: str) -> str:
        text = cls._required_text(value, HTML_FIELD_MAX_LENGTH)
        # The snapshot contains plain, untrusted text, not executable HTML.
        rendered = "<p>" + escape(text, quote=False).replace("\n", "<br/>") + "</p>"
        if len(rendered) > HTML_FIELD_MAX_LENGTH:
            raise ValueError("Encoded Problem HTML exceeds the field limit.")
        return rendered

    @classmethod
    def build_payload(
        cls,
        snapshot: ProblemCreationSnapshot,
        idempotency_key: UUID,
    ) -> dict[str, str]:
        """Construct the exact writable fields from the immutable snapshot."""
        if not isinstance(snapshot, ProblemCreationSnapshot):
            raise ValueError("A validated Problem creation snapshot is required.")

        root_cause = cls._required_text(snapshot.root_cause, HTML_FIELD_MAX_LENGTH)
        cause_notes = cls._required_text(snapshot.cause_notes, HTML_FIELD_MAX_LENGTH)
        payload = {
            "short_description": cls._required_text(
                snapshot.short_description, SHORT_DESCRIPTION_MAX_LENGTH
            ),
            "description": cls._required_text(
                snapshot.description, DESCRIPTION_MAX_LENGTH
            ),
            "cause_notes": cls._html_text(
                f"Root cause: {root_cause}\n\nSupporting evidence: {cause_notes}"
            ),
            "correlation_id": cls._correlation_id(idempotency_key),
            "state": ProblemState.NEW.value,
        }

        for field, value in (
            ("workaround", snapshot.workaround),
            ("fix_notes", snapshot.fix_recommendation),
        ):
            if value is not None:
                payload[field] = cls._html_text(value)

        if snapshot.category is not None:
            payload["category"] = cls._required_text(
                snapshot.category, CATEGORY_MAX_LENGTH
            )
        for field, value in (
            ("business_service", snapshot.business_service),
            ("cmdb_ci", snapshot.configuration_item),
        ):
            if value is not None:
                payload[field] = cls._sys_id(value)
        return payload

    @staticmethod
    def _result(response):
        try:
            data = response.json()
            if not isinstance(data, dict) or "result" not in data:
                raise ValueError("Missing ServiceNow result.")
            return data["result"]
        except (TypeError, ValueError, AttributeError) as exc:
            raise ProblemWriteVerificationError("Invalid ServiceNow response.") from exc

    @classmethod
    def _reference(
        cls,
        record: dict,
        correlation_id: str,
    ) -> ServiceNowProblemReference:
        if not isinstance(record, dict):
            raise ProblemWriteVerificationError("Invalid ServiceNow Problem record.")
        try:
            sys_id = cls._sys_id(record.get("sys_id"))
        except ValueError as exc:
            raise ProblemWriteVerificationError("Invalid remote Problem identifier.") from exc
        number = record.get("number")
        if (
            not isinstance(number, str)
            or not number.strip()
            or len(number) > 160
            or record.get("correlation_id") != correlation_id
        ):
            raise ProblemWriteVerificationError("Remote Problem identity mismatch.")
        return ServiceNowProblemReference(
            sys_id=sys_id,
            number=number,
            correlation_id=correlation_id,
        )

    @classmethod
    def _verify_payload(
        cls,
        record: dict,
        payload: dict[str, str],
    ) -> ServiceNowProblemReference:
        reference = cls._reference(record, payload["correlation_id"])
        for field, expected in payload.items():
            actual = record.get(field)
            if field in cls._REFERENCE_FIELDS and isinstance(actual, dict):
                actual = actual.get("value")
            if not isinstance(actual, str):
                raise ProblemWriteVerificationError("A required Problem field is unavailable.")
            if field in cls._HTML_FIELDS:
                actual = _SafeHTMLText.text(actual)
                expected = _SafeHTMLText.text(expected)
            if actual != expected:
                raise ProblemWriteVerificationError(
                    f"Remote Problem field did not match approved creation data: {field}."
                )
        return reference

    def get_problem_by_sys_id(self, sys_id: str) -> dict:
        sys_id = self._sys_id(sys_id)
        response = self._client.get(
            endpoint=f"{PROBLEM}/{sys_id}",
            params={
                "sysparm_fields": self._FIELDS,
                "sysparm_display_value": "false",
            },
        )
        result = self._result(response)
        if not isinstance(result, dict) or result.get("sys_id") != sys_id:
            raise ProblemWriteVerificationError("Remote Problem identifier mismatch.")
        return result

    def find_problem_by_correlation(
        self, idempotency_key: UUID
    ) -> dict | None:
        """Read-only exact lookup; reject duplicate or mismatched identities."""
        correlation_id = self._correlation_id(idempotency_key)
        response = self._client.get(
            endpoint=PROBLEM,
            params={
                "sysparm_query": f"correlation_id={correlation_id}",
                "sysparm_fields": self._FIELDS,
                "sysparm_limit": "2",
                "sysparm_display_value": "false",
            },
        )
        result = self._result(response)
        if not isinstance(result, list) or len(result) > 1:
            raise ProblemWriteVerificationError("Ambiguous remote Problem correlation.")
        if not result:
            return None
        self._reference(result[0], correlation_id)
        return result[0]

    def reconcile_problem(
        self,
        *,
        snapshot: ProblemCreationSnapshot,
        idempotency_key: UUID,
    ) -> ServiceNowProblemReference | None:
        """Verify an existing correlation and payload without a remote write.

        An empty result is not proof that a previous POST had no effect.
        The caller must keep uncertain executions blocked from creation retry.
        """
        payload = self.build_payload(snapshot, idempotency_key)
        match = self.find_problem_by_correlation(idempotency_key)
        if match is None:
            return None
        reference = self._verify_payload(match, payload)
        current = self.get_problem_by_sys_id(reference.sys_id)
        checked = self._verify_payload(current, payload)
        if checked != reference:
            raise ProblemWriteVerificationError("Remote Problem identity changed.")
        return checked

    def create_problem(
        self,
        *,
        snapshot: ProblemCreationSnapshot,
        idempotency_key: UUID,
    ) -> ServiceNowProblemReference:
        """Issue at most one POST, only after a fresh committed execution claim.

        Existing verified correlation records are reused. Any ambiguity
        following POST becomes a reconciliation-required error.
        """
        payload = self.build_payload(snapshot, idempotency_key)
        existing = self.reconcile_problem(
            snapshot=snapshot,
            idempotency_key=idempotency_key,
        )
        if existing is not None:
            return existing

        try:
            response = self._client.post(endpoint=PROBLEM, json=payload)
            result = self._result(response)
            if not isinstance(result, dict):
                raise ProblemWriteVerificationError("Invalid Problem creation response.")
            created_sys_id = self._sys_id(result.get("sys_id"))
            created_number = result.get("number")
            if not isinstance(created_number, str) or not created_number.strip():
                raise ProblemWriteVerificationError("Missing native Problem number.")

            # Verify the returned record and the uniqueness of the correlation.
            current = self.get_problem_by_sys_id(created_sys_id)
            verified = self._verify_payload(current, payload)
            matching = self.reconcile_problem(
                snapshot=snapshot,
                idempotency_key=idempotency_key,
            )
            if (
                verified.number != created_number
                or matching is None
                or matching != verified
            ):
                raise ProblemWriteVerificationError("Created Problem identity is ambiguous.")
            return verified

        except Exception as exc:
            # The remote side effect may already exist. Never retry here.
            raise ProblemCreationUncertainError(
                "Problem creation requires read-only reconciliation."
            ) from exc

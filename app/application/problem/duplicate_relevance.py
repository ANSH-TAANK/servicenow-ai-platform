"""
Strict contract for optional AI-assisted duplicate relevance review.

A positive unrelated assessment is only a screening result, not a
confirmed causal conclusion or authorization to create a Problem.
"""

import json
import re
from typing import Protocol

MAX_REVIEW_RECORDS = 32
MAX_FIELD_LENGTH = 4000
MAX_PAYLOAD_LENGTH = 80000

CANDIDATE_FIELDS = frozenset(
    {
        "short_description",
        "description",
        "root_cause",
        "cause_notes",
    }
)

EXISTING_FIELDS = frozenset(
    {
        "short_description",
        "description",
        "cause_notes",
    }
)

RESPONSE_FIELDS = frozenset(
    {
        "problem_sys_id",
        "decision",
        "candidate_field",
        "candidate_quote",
        "existing_field",
        "existing_quote",
    }
)


class DuplicateRelevanceProvider(Protocol):
    """Return JSON assessments of the supplied comparisons."""

    def review(
        self,
        *,
        candidate: dict[str, str],
        existing_problems: list[dict[str, str]],
    ) -> str: ...


def _unique_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate relevance response key.")
        result[key] = value
    return result


def _validate_source(
    record: dict[str, str],
    fields: frozenset[str],
) -> None:

    if set(record) != fields:
        raise ValueError("Invalid relevance source fields.")

    if any(
        not isinstance(value, str) or len(value) > MAX_FIELD_LENGTH
        for value in record.values()
    ):
        raise ValueError("Invalid or oversized relevance source.")


def validate_relevance_inputs(
    *,
    candidate: dict[str, str],
    existing_problems: list[dict[str, str]],
) -> None:
    """Reject oversized or ambiguous batches instead of truncating evidence."""

    _validate_source(candidate, CANDIDATE_FIELDS)

    if (
        not candidate["short_description"].strip()
        or not candidate["root_cause"].strip()
    ):
        raise ValueError("Candidate symptom and proposed cause are required.")

    if not 1 <= len(existing_problems) <= MAX_REVIEW_RECORDS:
        raise ValueError("Invalid relevance batch size.")

    seen: set[str] = set()

    for record in existing_problems:
        _validate_source(record, EXISTING_FIELDS | {"problem_sys_id"})

        problem_id = record["problem_sys_id"]

        if re.fullmatch(r"[0-9a-f]{32}", problem_id) is None or problem_id in seen:
            raise ValueError("Invalid or duplicate Problem identity.")

        if not record["short_description"].strip():
            raise ValueError("Existing Problem symptom is required.")

        seen.add(problem_id)

    payload = json.dumps(
        {"candidate": candidate, "existing_problems": existing_problems},
        ensure_ascii=False,
    )

    if len(payload) > MAX_PAYLOAD_LENGTH:
        raise ValueError("Relevance payload exceeds the bounded limit.")


def _validate_quote(
    *,
    field: object,
    quote: object,
    record: dict[str, str],
    allowed: frozenset[str],
) -> str:

    if not isinstance(field, str) or field not in allowed:
        raise ValueError("Invalid relevance evidence field.")

    if (
        not isinstance(quote, str)
        or len(quote.strip()) < 8
        or len(quote) > 1000
        or quote not in record[field]
    ):
        raise ValueError("Invalid relevance evidence quotation.")

    return quote


def parse_relevance_response(
    *,
    response_text: str,
    candidate: dict[str, str],
    existing_problems: list[dict[str, str]],
) -> set[str]:
    """Return only fully validated unrelated assessments.

    An invalid response rejects the whole batch. An uncertain assessment
    never promotes a comparison to DISTINCT.
    """

    validate_relevance_inputs(
        candidate=candidate,
        existing_problems=existing_problems,
    )

    if not isinstance(response_text, str) or len(response_text) > MAX_PAYLOAD_LENGTH:
        raise ValueError("Invalid relevance response.")

    payload = json.loads(response_text, object_pairs_hook=_unique_keys)

    if not isinstance(payload, dict) or set(payload) != {"comparisons"}:
        raise ValueError("Invalid relevance response structure.")

    comparisons = payload["comparisons"]

    if not isinstance(comparisons, list) or len(comparisons) != len(existing_problems):
        raise ValueError("Relevance response coverage mismatch.")

    existing_by_id = {record["problem_sys_id"]: record for record in existing_problems}

    seen: set[str] = set()
    unrelated: set[str] = set()

    for item in comparisons:

        if not isinstance(item, dict) or set(item) != RESPONSE_FIELDS:
            raise ValueError("Invalid relevance comparison structure.")

        problem_id = item["problem_sys_id"]

        if (
            not isinstance(problem_id, str)
            or problem_id not in existing_by_id
            or problem_id in seen
        ):
            raise ValueError("Invalid relevance response identity.")

        seen.add(problem_id)

        decision = item["decision"]

        if decision == "uncertain":

            if any(
                item[field] is not None
                for field in (
                    "candidate_field",
                    "candidate_quote",
                    "existing_field",
                    "existing_quote",
                )
            ):
                raise ValueError("Uncertain assessments must not assert evidence.")

            continue

        if decision != "clearly_unrelated":
            raise ValueError("Invalid relevance decision.")

        candidate_quote = _validate_quote(
            field=item["candidate_field"],
            quote=item["candidate_quote"],
            record=candidate,
            allowed=CANDIDATE_FIELDS,
        )

        existing_quote = _validate_quote(
            field=item["existing_field"],
            quote=item["existing_quote"],
            record=existing_by_id[problem_id],
            allowed=EXISTING_FIELDS,
        )

        if candidate_quote.strip().casefold() == existing_quote.strip().casefold():
            raise ValueError("Identical quotations do not support separation.")

        unrelated.add(problem_id)

    if seen != set(existing_by_id):
        raise ValueError("Relevance response omitted an existing Problem.")

    return unrelated

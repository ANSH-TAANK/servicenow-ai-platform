"""Immutable residual duplicate-screening evidence for human review.

Only the trusted, successfully completed screening pipeline may produce
this evidence. It is not a duplicate clearance or an execution permission.
"""

import hashlib
import json
import re
from dataclasses import dataclass


def build_existing_problems_fingerprint(problems: list[dict]) -> str:
    """Bind the complete retrieved Problem inventory, independent of order."""
    by_id: dict[str, dict] = {}
    for problem in problems:
        if not isinstance(problem, dict):
            raise ValueError("Invalid existing Problem record.")
        sys_id = problem.get("sys_id")
        if isinstance(sys_id, dict):
            sys_id = sys_id.get("value")
        if not isinstance(sys_id, str) or not re.fullmatch(r"[0-9a-f]{32}", sys_id):
            raise ValueError("Invalid existing Problem identifier.")
        if sys_id in by_id:
            raise ValueError("Duplicate existing Problem identifier.")
        by_id[sys_id] = problem
    try:
        data = json.dumps(
            [by_id[key] for key in sorted(by_id)],
            sort_keys=True,
            ensure_ascii=False,
            allow_nan=False,
            separators=(",", ":"),
        )
    except (TypeError, ValueError) as exc:
        raise ValueError("Invalid existing Problem evidence.") from exc
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


@dataclass(frozen=True, slots=True)
class DuplicateReviewMatch:
    """One unresolved low-relevance comparison, as seen during screening."""

    problem_sys_id: str
    number: str
    state: str
    short_description: str
    description: str
    cause_notes: str
    reasons: tuple[str, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.problem_sys_id, str) or not re.fullmatch(
            r"[0-9a-f]{32}", self.problem_sys_id
        ):
            raise ValueError("Invalid duplicate review Problem identifier.")
        for value, maximum in (
            (self.number, 160),
            (self.state, 160),
            (self.short_description, 4000),
            (self.description, 4000),
            (self.cause_notes, 4000),
        ):
            if not isinstance(value, str) or len(value) > maximum:
                raise ValueError("Invalid duplicate review text.")
        if not self.state.strip():
            raise ValueError("Duplicate review requires a known Problem state.")
        if not any(x.strip() for x in (
            self.short_description, self.description, self.cause_notes
        )):
            raise ValueError("Duplicate review requires comparison text.")
        if (
            not isinstance(self.reasons, tuple)
            or not 1 <= len(self.reasons) <= 64
            or any(
                not isinstance(reason, str)
                or not reason.strip()
                or len(reason) > 500
                for reason in self.reasons
            )
        ):
            raise ValueError("Invalid duplicate review reasons.")


@dataclass(frozen=True, slots=True)
class DuplicateReviewEvidence:
    """Exactly the residual comparisons needing acknowledgement in approval."""

    existing_problems_fingerprint: str
    comparisons: tuple[DuplicateReviewMatch, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.existing_problems_fingerprint, str) or not re.fullmatch(
            r"[0-9a-f]{64}", self.existing_problems_fingerprint
        ):
            raise ValueError("Invalid existing Problems fingerprint.")
        if (
            not isinstance(self.comparisons, tuple)
            or not 1 <= len(self.comparisons) <= 32
            or any(not isinstance(item, DuplicateReviewMatch) for item in self.comparisons)
        ):
            raise ValueError("Invalid duplicate review comparisons.")
        ids = [item.problem_sys_id for item in self.comparisons]
        if ids != sorted(set(ids)):
            raise ValueError("Duplicate review comparisons must be unique and sorted.")

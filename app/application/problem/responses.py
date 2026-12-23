"""
Problem Management Responses

Purpose:
- Define response contracts for Problem Management workflows.
- Represent recurring incident analysis results.
- Return structured Root Cause Analysis findings.
- Support internal creation candidate preparation.
"""

from dataclasses import dataclass, field

from app.application.problem.creation_contract import ProblemCreationSnapshot
from app.domain.problem.entities import Problem, RCAAnalysis

# ============================================================
# Problem Analysis Response
# ============================================================


@dataclass
class ProblemAnalysisResponse:
    """
    Represents the result of historical incident analysis.
    """

    problems_identified: list[Problem] = field(
        default_factory=list,
    )

    analyses: list[RCAAnalysis] = field(
        default_factory=list,
    )

    incidents_analyzed: int = 0
    recurring_patterns_found: int = 0
    problems_created: int = 0

    dry_run: bool = True
    message: str | None = None

    # Internal review preparation data.
    # Not exposed by the existing public API response schema.

    creation_snapshots: list[ProblemCreationSnapshot] = field(
        default_factory=list,
    )

    creation_snapshot_failures: int = 0

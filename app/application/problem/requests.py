"""
Problem Management Requests

Purpose:

- Define input contracts for Problem Management workflows.
- Specify the parameters required for historical incident analysis.

This module DOES NOT:

- Execute Problem Management business logic.
- Access ServiceNow APIs.
- Perform database operations.
"""

from dataclasses import dataclass

# ============================================================
# Problem Analysis Request
# ============================================================


@dataclass(frozen=True)
class ProblemAnalysisRequest:
    """
    Represents a request to analyse historical incidents.
    """

    lookback_days: int = 90
    minimum_incidents: int = 5
    batch_size: int = 100
    dry_run: bool = True

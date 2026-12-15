"""
Problem Management Validators

Purpose:

- Validate Problem Management domain data.
- Enforce Root Cause Analysis validation rules.
- Prevent invalid data from progressing through the application.

This module DOES NOT:

- Define API request validation.
- Access database records.
- Call ServiceNow APIs.
"""

from app.domain.problem.entities import Problem, RCAAnalysis
from app.domain.problem.enums import AnalysisOutcome, RCAStatus

# ============================================================
# Problem Validator
# ============================================================


class ProblemValidator:
    """
    Validates Problem domain entities.
    """

    @staticmethod
    def validate(problem: Problem) -> None:
        """
        Validate the required Problem information.
        """

        if not problem.short_description.strip():
            raise ValueError("Problem short description cannot be empty.")

        if not problem.description.strip():
            raise ValueError("Problem description cannot be empty.")

        if len(problem.supporting_incident_sys_ids) < 2:
            raise ValueError("At least two supporting incidents are required.")

        if len(set(problem.supporting_incident_sys_ids)) != len(
            problem.supporting_incident_sys_ids
        ):
            raise ValueError("Supporting incident identifiers must be unique.")


# ============================================================
# RCA Validator
# ============================================================


class RCAValidator:
    """
    Validates Root Cause Analysis domain entities.
    """

    @staticmethod
    def validate(analysis: RCAAnalysis) -> None:
        """
        Validate Root Cause Analysis results.
        """

        if not 0.0 <= analysis.confidence <= 1.0:
            raise ValueError("RCA confidence must be between 0.0 and 1.0.")

        if analysis.outcome == AnalysisOutcome.ROOT_CAUSE_IDENTIFIED and not (
            analysis.root_cause and analysis.root_cause.strip()
        ):
            raise ValueError("Root cause is required when a root cause is identified.")

        if (
            analysis.status == RCAStatus.COMPLETED
            and analysis.outcome == AnalysisOutcome.INSUFFICIENT_EVIDENCE
        ):
            if analysis.root_cause:
                raise ValueError(
                    "Root cause must not be provided when evidence is insufficient."
                )

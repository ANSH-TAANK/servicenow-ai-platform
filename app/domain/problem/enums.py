"""
Problem Management Enums

Purpose:

- Define controlled values for Problem Management.
- Represent the native ServiceNow Problem lifecycle.
- Track Root Cause Analysis progress and outcomes.

This module DOES NOT:

- Perform Problem Management business logic.
- Call ServiceNow APIs.
- Define database models or API schemas.
"""

from enum import Enum

# ============================================================
# Problem State
# ============================================================


class ProblemState(str, Enum):
    """
    Represents the native ServiceNow Problem lifecycle states.
    """

    NEW = "1"
    ASSESS = "2"
    ROOT_CAUSE_ANALYSIS = "3"
    FIX_IN_PROGRESS = "4"
    RESOLVED = "6"
    CLOSED = "7"


# ============================================================
# Root Cause Analysis Status
# ============================================================


class RCAStatus(str, Enum):
    """
    Represents the progress of a Root Cause Analysis.
    """

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    INCONCLUSIVE = "inconclusive"


# ============================================================
# Root Cause Analysis Outcome
# ============================================================


class AnalysisOutcome(str, Enum):
    """
    Represents the outcome of a Root Cause Analysis.
    """

    ROOT_CAUSE_IDENTIFIED = "root_cause_identified"
    WORKAROUND_IDENTIFIED = "workaround_identified"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    NO_RECURRING_PATTERN = "no_recurring_pattern"

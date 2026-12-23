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

    State values verified against the ServiceNow Problem
    table's active dictionary choices.
    """

    NEW = "101"
    ASSESS = "102"
    ROOT_CAUSE_ANALYSIS = "103"
    FIX_IN_PROGRESS = "104"
    RESOLVED = "106"
    CLOSED = "107"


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


# ============================================================
# Problem Candidate Review Status
# ============================================================


class ProblemReviewStatus(str, Enum):
    """Human review lifecycle of a Problem candidate."""

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    STALE = "stale"


# ============================================================
# Problem Creation Execution Status
# ============================================================


class ProblemExecutionStatus(str, Enum):
    """Execution lifecycle of an approved Problem candidate."""

    NOT_STARTED = "not_started"
    BLOCKED = "blocked"
    CREATING = "creating"
    CREATED = "created"
    LINKING = "linking"
    COMPLETED = "completed"
    PARTIAL_FAILURE = "partial_failure"
    RECONCILIATION_REQUIRED = "reconciliation_required"

"""
Problem Candidate Approval Service

Purpose:
- Submit validated Problem candidates for human review.
- Persist immutable Problem creation snapshots.
- Retrieve authorized Problem candidates.
- Approve or reject submitted candidates.
- Preserve approval audit information.
- Manage database transaction boundaries.
- Allow retrieval and review without AI provider initialization.

This module DOES NOT:
- Create ServiceNow Problems.
- Associate ServiceNow incidents.
- Execute approved Problem candidates.
- Define HTTP endpoints.
"""

import asyncio
import re
from dataclasses import dataclass
from datetime import datetime
from hmac import compare_digest
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.application.problem.access_policy import ProblemAccessPolicy
from app.application.problem.creation_contract import ProblemCreationSnapshot
from app.application.problem.requests import ProblemAnalysisRequest
from app.application.problem.service import ProblemManagementService
from app.application.problem.snapshot_codec import ProblemSnapshotCodec
from app.domain.problem.enums import ProblemExecutionStatus, ProblemReviewStatus
from app.infrastructure.database.models.problem_candidate import ProblemCandidate
from app.infrastructure.database.repositories.problem_candidate import (
    ProblemCandidateRepository,
)

# ============================================================
# Application Exceptions
# ============================================================


class ProblemCandidateNotFoundError(LookupError):
    """The requested candidate could not be found."""


class ProblemCandidateConflictError(RuntimeError):
    """The requested candidate operation conflicts with its state."""


class ProblemCandidateIntegrityError(ProblemCandidateConflictError):
    """The stored candidate snapshot failed integrity verification."""


# ============================================================
# Candidate Response Contract
# ============================================================


@dataclass(frozen=True, slots=True)
class ProblemCandidateView:
    """Authorized application-level representation of a candidate."""

    candidate_id: UUID

    instance_url: str

    submitted_by_id: UUID

    snapshot: ProblemCreationSnapshot

    snapshot_digest: str

    review_status: ProblemReviewStatus

    execution_status: ProblemExecutionStatus

    created_at: datetime

    reviewed_by_id: UUID | None = None

    reviewed_at: datetime | None = None

    review_notes: str | None = None

    servicenow_sys_id: str | None = None

    servicenow_number: str | None = None


# ============================================================
# Submission Response Contract
# ============================================================


@dataclass(frozen=True, slots=True)
class ProblemCandidateSubmissionResult:
    """Result of candidate analysis and registration."""

    incidents_analyzed: int

    recurring_patterns_found: int

    candidates: tuple[ProblemCandidateView, ...]

    created_count: int

    already_registered_count: int

    skipped_count: int

    snapshot_failures: int


# ============================================================
# Candidate Approval Service
# ============================================================


class ProblemCandidateApprovalService:
    """
    Manage the Problem candidate review lifecycle.

    This service owns transaction boundaries for its
    request-scoped database session.

    Historical analysis is required only for candidate submission.

    ServiceNow execution remains a separate responsibility.
    """

    # ========================================================
    # Constructor
    # ========================================================

    def __init__(
        self,
        db: AsyncSession,
        analysis_service: ProblemManagementService | None = None,
    ) -> None:
        """
        Initialize the Problem candidate approval service.

        Args:
            db:
                Request-scoped asynchronous database session.

            analysis_service:
                Optional historical Problem analysis service.
                Required only when submitting new candidates.
        """

        self._db = db

        self._analysis_service = analysis_service

        self._repository = ProblemCandidateRepository(db)

        self._access_policy = ProblemAccessPolicy(db)

    # ========================================================
    # Snapshot Verification
    # ========================================================

    @staticmethod
    def _restore_snapshot(
        candidate: ProblemCandidate,
    ) -> ProblemCreationSnapshot:
        """
        Restore and verify a persisted creation snapshot.
        """

        try:
            return ProblemSnapshotCodec.deserialize(
                snapshot=candidate.snapshot,
                snapshot_digest=candidate.snapshot_digest,
                evidence_fingerprint=(candidate.evidence_fingerprint),
                snapshot_schema_version=(candidate.snapshot_schema_version),
            )

        except (ValueError, TypeError) as exc:
            raise ProblemCandidateIntegrityError(
                "Stored Problem candidate snapshot is invalid."
            ) from exc

    # ========================================================
    # Candidate Mapping
    # ========================================================

    @classmethod
    def _to_view(
        cls,
        candidate: ProblemCandidate,
    ) -> ProblemCandidateView:
        """
        Convert an ORM candidate into an immutable
        application response.
        """

        snapshot = cls._restore_snapshot(candidate)

        return ProblemCandidateView(
            candidate_id=candidate.id,
            instance_url=candidate.instance_url,
            submitted_by_id=candidate.submitted_by_id,
            snapshot=snapshot,
            snapshot_digest=candidate.snapshot_digest,
            review_status=candidate.review_status,
            execution_status=candidate.execution_status,
            created_at=candidate.created_at,
            reviewed_by_id=candidate.reviewed_by_id,
            reviewed_at=candidate.reviewed_at,
            review_notes=candidate.review_notes,
            servicenow_sys_id=candidate.servicenow_sys_id,
            servicenow_number=candidate.servicenow_number,
        )

    # ========================================================
    # Candidate Submission
    # ========================================================

    async def submit_analysis(
        self,
        *,
        user_id: UUID,
        request: ProblemAnalysisRequest,
    ) -> ProblemCandidateSubmissionResult:
        """
        Analyse historical incidents and register eligible
        Problem creation snapshots for human review.

        No ServiceNow records are modified.
        """

        # ----------------------------------------------------
        # Validate execution mode
        # ----------------------------------------------------

        if request.dry_run is not True:
            raise ValueError("Problem candidate submission requires dry-run analysis.")

        # ----------------------------------------------------
        # Require the historical analysis service
        # ----------------------------------------------------

        analysis_service = self._analysis_service

        if analysis_service is None:
            raise RuntimeError("Problem analysis service is not configured.")

        try:
            # ------------------------------------------------
            # 1. Authorize submission
            # ------------------------------------------------

            await self._access_policy.require_submitter(
                user_id,
            )

            # End the read transaction before potentially
            # slow external ServiceNow and AI operations.

            await self._db.rollback()

            # ------------------------------------------------
            # 2. Run analysis outside the event loop
            # ------------------------------------------------

            result = await asyncio.to_thread(
                analysis_service.run_analysis,
                request,
                collect_creation_snapshots=True,
            )

            # ------------------------------------------------
            # 3. Recheck authorization
            # ------------------------------------------------

            await self._access_policy.require_submitter(
                user_id,
            )

            instance_url = self._access_policy.instance_url

            # ------------------------------------------------
            # 4. Initialize submission results
            # ------------------------------------------------

            candidates: list[ProblemCandidateView] = []

            processed_digests: set[str] = set()

            created_count = 0

            already_registered_count = 0

            skipped_count = 0

            # ------------------------------------------------
            # 5. Register validated snapshots
            # ------------------------------------------------

            for snapshot in result.creation_snapshots:

                serialized = ProblemSnapshotCodec.serialize(
                    snapshot,
                )

                if serialized.snapshot_digest in processed_digests:
                    continue

                processed_digests.add(
                    serialized.snapshot_digest,
                )

                registration = await self._repository.register_snapshot(
                    instance_url=instance_url,
                    submitted_by_id=user_id,
                    snapshot=serialized.snapshot,
                    snapshot_digest=(serialized.snapshot_digest),
                    evidence_fingerprint=(serialized.evidence_fingerprint),
                    snapshot_schema_version=(serialized.snapshot_schema_version),
                )

                candidate = registration.candidate

                # Do not expose candidates belonging to
                # another submitter through submission.

                if candidate.submitted_by_id != user_id:
                    skipped_count += 1
                    continue

                candidates.append(
                    self._to_view(candidate),
                )

                if registration.created:
                    created_count += 1
                else:
                    already_registered_count += 1

            # ------------------------------------------------
            # 6. Commit candidate registration
            # ------------------------------------------------

            response = ProblemCandidateSubmissionResult(
                incidents_analyzed=result.incidents_analyzed,
                recurring_patterns_found=(result.recurring_patterns_found),
                candidates=tuple(candidates),
                created_count=created_count,
                already_registered_count=(already_registered_count),
                skipped_count=skipped_count,
                snapshot_failures=(result.creation_snapshot_failures),
            )

            await self._db.commit()

            return response

        except Exception:
            await self._db.rollback()
            raise

    # ========================================================
    # Retrieve Candidate
    # ========================================================

    async def get_candidate(
        self,
        *,
        user_id: UUID,
        candidate_id: UUID,
    ) -> ProblemCandidateView:
        """
        Retrieve an authorized Problem candidate.

        Submitters may access their own candidates.
        Reviewers may access candidates for the configured
        ServiceNow instance.
        """

        try:
            is_reviewer = await self._access_policy.require_reader(
                user_id,
            )

            candidate = await self._repository.get_by_id(
                candidate_id,
                instance_url=self._access_policy.instance_url,
            )

            if candidate is None:
                raise ProblemCandidateNotFoundError("Problem candidate not found.")

            if not is_reviewer and candidate.submitted_by_id != user_id:
                raise ProblemCandidateNotFoundError("Problem candidate not found.")

            return self._to_view(candidate)

        finally:
            await self._db.rollback()

    # ========================================================
    # Pending Review Queue
    # ========================================================

    async def list_pending_review(
        self,
        *,
        reviewer_id: UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[ProblemCandidateView, ...]:
        """
        Retrieve pending candidates for an authorized reviewer.
        """

        try:
            await self._access_policy.require_reviewer(
                reviewer_id,
            )

            candidates = await self._repository.list_pending_review(
                instance_url=(self._access_policy.instance_url),
                limit=limit,
                offset=offset,
            )

            return tuple(self._to_view(candidate) for candidate in candidates)

        finally:
            await self._db.rollback()

    # ========================================================
    # Record Review Decision
    # ========================================================

    async def _record_review(
        self,
        *,
        reviewer_id: UUID,
        candidate_id: UUID,
        expected_snapshot_digest: str,
        decision: ProblemReviewStatus,
        review_notes: str,
        duplicate_review_confirmed: bool = False,
    ) -> ProblemCandidateView:
        """
        Record an authorized review decision against
        the exact candidate snapshot reviewed.
        """

        # ----------------------------------------------------
        # Validate the requested review decision
        # ----------------------------------------------------

        if decision not in (
            ProblemReviewStatus.APPROVED,
            ProblemReviewStatus.REJECTED,
        ):
            raise ValueError("Invalid Problem review decision.")

        # ----------------------------------------------------
        # Validate review notes
        # ----------------------------------------------------

        if not isinstance(review_notes, str):
            raise ValueError("Review notes must be a string.")

        normalized_notes = review_notes.strip()

        if not normalized_notes:
            raise ValueError("Review notes are required.")

        if len(normalized_notes) > 500:
            raise ValueError("Review notes cannot exceed 500 characters.")

        # ----------------------------------------------------
        # Validate the expected snapshot digest
        # ----------------------------------------------------

        if (
            not isinstance(expected_snapshot_digest, str)
            or re.fullmatch(
                r"[0-9a-f]{64}",
                expected_snapshot_digest,
            )
            is None
        ):
            raise ValueError("Invalid expected snapshot digest.")

        try:
            # ------------------------------------------------
            # 1. Authorize reviewer before candidate lookup
            # ------------------------------------------------

            await self._access_policy.require_reviewer(
                reviewer_id,
            )

            instance_url = self._access_policy.instance_url

            # ------------------------------------------------
            # 2. Lock candidate for review
            # ------------------------------------------------

            candidate = await self._repository.get_for_update(
                candidate_id,
                instance_url=instance_url,
            )

            if candidate is None:
                raise ProblemCandidateNotFoundError("Problem candidate not found.")

            # ------------------------------------------------
            # 3. Prevent self-review
            # ------------------------------------------------

            await self._access_policy.require_review_decision(
                reviewer_id=reviewer_id,
                submitted_by_id=candidate.submitted_by_id,
            )

            # ------------------------------------------------
            # 4. Validate lifecycle
            # ------------------------------------------------

            if candidate.review_status is not ProblemReviewStatus.PENDING:
                raise ProblemCandidateConflictError(
                    "Problem candidate is no longer pending review."
                )

            if candidate.execution_status is not ProblemExecutionStatus.NOT_STARTED:
                raise ProblemCandidateConflictError(
                    "Problem candidate execution has already changed."
                )

            # ------------------------------------------------
            # 5. Verify the exact reviewed snapshot
            # ------------------------------------------------

            snapshot = self._restore_snapshot(candidate)

            if not compare_digest(
                candidate.snapshot_digest,
                expected_snapshot_digest,
            ):
                raise ProblemCandidateConflictError(
                    "The reviewed snapshot does not match " "the stored candidate."
                )

            # ------------------------------------------------
            # 6. Require explicit confirmation of residual duplicate evidence.
            # An approved v2 snapshot is an audited acknowledgement of the
            # exact dossier bound to the reviewed digest.
            if (
                decision is ProblemReviewStatus.APPROVED
                and snapshot.duplicate_review is not None
                and duplicate_review_confirmed is not True
            ):
                raise ProblemCandidateConflictError(
                    "Review the remaining duplicate comparisons and explicitly "
                    "confirm them before approving this candidate."
                )

            # 7. Persist review decision
            # ------------------------------------------------

            updated_candidate = await self._repository.record_review(
                candidate_id=candidate_id,
                instance_url=instance_url,
                reviewed_by_id=reviewer_id,
                decision=decision,
                review_notes=normalized_notes,
            )

            if updated_candidate is None:
                raise ProblemCandidateConflictError(
                    "Problem candidate review state has changed."
                )

            response = self._to_view(updated_candidate)

            # ------------------------------------------------
            # 8. Commit review decision
            # ------------------------------------------------

            await self._db.commit()

            return response

        except Exception:
            await self._db.rollback()
            raise

    # ========================================================
    # Approve Candidate
    # ========================================================

    async def approve_candidate(
        self,
        *,
        reviewer_id: UUID,
        candidate_id: UUID,
        expected_snapshot_digest: str,
        review_notes: str,
        duplicate_review_confirmed: bool = False,
    ) -> ProblemCandidateView:
        """
        Approve a candidate for future execution.

        Approval does not create a ServiceNow Problem.
        """

        return await self._record_review(
            reviewer_id=reviewer_id,
            candidate_id=candidate_id,
            expected_snapshot_digest=(expected_snapshot_digest),
            decision=ProblemReviewStatus.APPROVED,
            review_notes=review_notes,
            duplicate_review_confirmed=duplicate_review_confirmed,
        )

    # ========================================================
    # Reject Candidate
    # ========================================================

    async def reject_candidate(
        self,
        *,
        reviewer_id: UUID,
        candidate_id: UUID,
        expected_snapshot_digest: str,
        review_notes: str,
    ) -> ProblemCandidateView:
        """
        Reject a pending Problem candidate.
        """

        return await self._record_review(
            reviewer_id=reviewer_id,
            candidate_id=candidate_id,
            expected_snapshot_digest=(expected_snapshot_digest),
            decision=ProblemReviewStatus.REJECTED,
            review_notes=review_notes,
        )

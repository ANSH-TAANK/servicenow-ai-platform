"""
Problem Candidate Execution Service

Purpose:
- Execute authorized and approved Problem candidates.
- Verify immutable candidate snapshots.
- Revalidate supporting incident and duplicate evidence.
- Coordinate concurrency-safe Problem creation.
- Persist verified native ServiceNow Problem references.
- Preserve uncertain creation outcomes for reconciliation.
- Link supporting incidents to the verified Problem.
- Route completed Problems to their operational owners.

This service DOES NOT:
- Generate fresh RCA.
- Approve candidates.
- Automatically retry uncertain creation requests.
- Automatically resolve or close ServiceNow Problems.
"""

import asyncio
import re
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from hmac import compare_digest
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.application.problem.access_policy import ProblemAccessPolicy
from app.application.problem.candidate_approval_service import (
    ProblemCandidateConflictError,
    ProblemCandidateIntegrityError,
    ProblemCandidateNotFoundError,
)
from app.application.problem.creation_contract import (
    ProblemCreationContract,
    ProblemCreationSnapshot,
)
from app.application.problem.duplicate_detector import (
    DuplicateDecision,
    DuplicateDetectionResult,
    ProblemDuplicateDetector,
)
from app.application.problem.duplicate_review import build_existing_problems_fingerprint
from app.application.problem.routing_service import (
    ProblemRoutingResult,
    ProblemRoutingService,
)
from app.application.problem.snapshot_codec import ProblemSnapshotCodec
from app.core.logging import get_logger
from app.domain.problem.enums import ProblemExecutionStatus, ProblemReviewStatus
from app.infrastructure.database.models.problem_candidate import ProblemCandidate
from app.infrastructure.database.repositories.problem_candidate import (
    ProblemCandidateRepository,
)
from app.infrastructure.servicenow.incident_link_service import (
    IncidentLinkConflictError,
    IncidentLinkVerificationError,
    ServiceNowIncidentLinkService,
)
from app.infrastructure.servicenow.problem_service import ServiceNowProblemService
from app.infrastructure.servicenow.problem_write_service import (
    ServiceNowProblemReference,
    ServiceNowProblemWriteService,
)

logger = get_logger(__name__)


# ============================================================
# Execution Exceptions
# ============================================================


class ProblemEvidenceChangedError(RuntimeError):
    """The reviewed candidate evidence is no longer current."""


# ============================================================
# Execution Response
# ============================================================


@dataclass(frozen=True, slots=True)
class ProblemExecutionResult:
    """Immutable representation of a candidate execution outcome."""

    candidate_id: UUID

    snapshot_digest: str

    review_status: ProblemReviewStatus

    execution_status: ProblemExecutionStatus

    servicenow_sys_id: str | None

    servicenow_number: str | None

    supporting_incidents_count: int

    linked_incidents_count: int

    execution_error: str | None

    routing: ProblemRoutingResult | None = None


# ============================================================
# Problem Candidate Execution Service
# ============================================================


class ProblemCandidateExecutionService:

    _CREATED_STATES = frozenset(
        {
            ProblemExecutionStatus.CREATED,
            ProblemExecutionStatus.LINKING,
            ProblemExecutionStatus.COMPLETED,
            ProblemExecutionStatus.PARTIAL_FAILURE,
        }
    )

    def __init__(
        self,
        db: AsyncSession,
        servicenow_service: ServiceNowProblemService,
        write_service: ServiceNowProblemWriteService,
        duplicate_detector: ProblemDuplicateDetector | None = None,
        incident_link_service: ServiceNowIncidentLinkService | None = None,
        routing_service: ProblemRoutingService | None = None,
    ) -> None:

        self._db = db

        self._repository = ProblemCandidateRepository(db)

        self._access_policy = ProblemAccessPolicy(db)

        self._servicenow_service = servicenow_service

        self._write_service = write_service

        self._duplicate_detector = duplicate_detector

        self._incident_link_service = incident_link_service

        self._routing_service = routing_service

    # ========================================================
    # Snapshot Validation
    # ========================================================

    @staticmethod
    def _restore_snapshot(
        candidate: ProblemCandidate,
    ) -> ProblemCreationSnapshot:

        try:

            return ProblemSnapshotCodec.deserialize(
                snapshot=candidate.snapshot,
                snapshot_digest=candidate.snapshot_digest,
                evidence_fingerprint=candidate.evidence_fingerprint,
                snapshot_schema_version=(candidate.snapshot_schema_version),
            )

        except (TypeError, ValueError) as exc:

            raise ProblemCandidateIntegrityError(
                "Stored Problem candidate snapshot is invalid."
            ) from exc

    @classmethod
    def _validate_approved_candidate(
        cls,
        *,
        candidate: ProblemCandidate,
        expected_snapshot_digest: str,
    ) -> ProblemCreationSnapshot:

        snapshot = cls._restore_snapshot(candidate)

        if not compare_digest(
            candidate.snapshot_digest,
            expected_snapshot_digest,
        ):
            raise ProblemCandidateConflictError(
                "The supplied snapshot digest does not match " "the approved candidate."
            )

        if candidate.review_status is not ProblemReviewStatus.APPROVED:

            raise ProblemCandidateConflictError(
                "Only approved Problem candidates can be executed."
            )

        if (
            candidate.reviewed_by_id is None
            or candidate.reviewed_at is None
            or not candidate.review_notes
            or candidate.reviewed_by_id == candidate.submitted_by_id
        ):

            raise ProblemCandidateIntegrityError(
                "Candidate approval information is invalid."
            )

        return snapshot

    # ========================================================
    # Execution Response Mapping
    # ========================================================

    @staticmethod
    def _to_result(
        candidate: ProblemCandidate,
        snapshot: ProblemCreationSnapshot,
    ) -> ProblemExecutionResult:

        return ProblemExecutionResult(
            candidate_id=candidate.id,
            snapshot_digest=candidate.snapshot_digest,
            review_status=candidate.review_status,
            execution_status=candidate.execution_status,
            servicenow_sys_id=candidate.servicenow_sys_id,
            servicenow_number=candidate.servicenow_number,
            supporting_incidents_count=len(snapshot.supporting_incident_sys_ids),
            linked_incidents_count=len(candidate.linked_incident_sys_ids),
            execution_error=candidate.execution_error,
        )

    # ========================================================
    # Expected Digest Validation
    # ========================================================

    @staticmethod
    def _validate_expected_digest(
        expected_snapshot_digest: str,
    ) -> None:

        if (
            not isinstance(expected_snapshot_digest, str)
            or re.fullmatch(
                r"[0-9a-f]{64}",
                expected_snapshot_digest,
            )
            is None
        ):

            raise ValueError("Invalid expected snapshot digest.")

    # ========================================================
    # Supporting Incident Revalidation
    # ========================================================

    def _validate_current_evidence(
        self,
        snapshot: ProblemCreationSnapshot,
    ) -> None:
        """
        Verify current incident evidence and duplicate screening.

        This method performs synchronous external reads and must
        be executed outside the asynchronous event loop.
        """

        incidents = self._servicenow_service.get_supporting_incidents(
            snapshot.supporting_incident_sys_ids,
        )

        # ----------------------------------------------------
        # 1. Verify current incident evidence fingerprint
        # ----------------------------------------------------

        fingerprint = ProblemCreationContract.build_evidence_fingerprint(
            incidents,
        )

        if not compare_digest(
            fingerprint,
            snapshot.evidence_fingerprint,
        ):

            raise ProblemEvidenceChangedError("Supporting incident evidence changed.")

        # ----------------------------------------------------
        # 2. Verify incident eligibility and associations
        # ----------------------------------------------------

        for incident in incidents:

            if (
                str(incident.get("state")) not in {"6", "7"}
                or incident.get("u_created_from") != "fastapi_ai_platform"
            ):

                raise ProblemEvidenceChangedError(
                    "A supporting incident is no longer eligible."
                )

            if "problem_id" not in incident:

                raise ProblemCandidateConflictError(
                    "Existing incident associations cannot be verified."
                )

            problem_reference = incident["problem_id"]

            if isinstance(problem_reference, dict):

                if "value" not in problem_reference:

                    raise ProblemCandidateConflictError(
                        "Invalid incident Problem reference."
                    )

                problem_reference = problem_reference["value"]

            if problem_reference is not None and (
                not isinstance(problem_reference, str) or problem_reference.strip()
            ):

                raise ProblemEvidenceChangedError(
                    "A supporting incident is already associated "
                    "with a Problem or has an invalid reference."
                )

        # ----------------------------------------------------
        # 3. Revalidate the existing approved snapshot
        # ----------------------------------------------------

        rebuilt_snapshot = ProblemCreationContract.build_snapshot(
            candidate=snapshot.to_problem(),
            analysis=snapshot.to_rca_analysis(),
            supporting_incidents=incidents,
            minimum_incidents=snapshot.minimum_incidents,
            duplicate_review=snapshot.duplicate_review,
        )

        if rebuilt_snapshot != snapshot:

            raise ProblemEvidenceChangedError(
                "Candidate snapshot no longer matches "
                "the validated incident evidence."
            )

        # ----------------------------------------------------
        # 4. Retrieve current existing Problems
        # ----------------------------------------------------

        existing_problems = (
            self._servicenow_service.get_existing_problems_for_execution()
        )

        # ----------------------------------------------------
        # 5. Revalidate previously reviewed duplicate evidence
        # ----------------------------------------------------

        duplicate_review = snapshot.duplicate_review

        if duplicate_review is not None:

            current_fingerprint = build_existing_problems_fingerprint(
                existing_problems,
            )

            if not compare_digest(
                current_fingerprint,
                duplicate_review.existing_problems_fingerprint,
            ):

                raise ProblemEvidenceChangedError(
                    "Existing Problem inventory changed after review."
                )

            return

        # ----------------------------------------------------
        # 6. Fresh screening for ordinary distinct candidates
        # ----------------------------------------------------

        if self._duplicate_detector is None:

            raise ProblemCandidateConflictError(
                "Execution duplicate screening is unavailable."
            )

        result = self._duplicate_detector.detect_duplicate(
            candidate=snapshot.to_problem(),
            analysis=snapshot.to_rca_analysis(),
            supporting_incidents=incidents,
            existing_problems=existing_problems,
        )

        if not isinstance(result, DuplicateDetectionResult):

            raise ProblemCandidateConflictError(
                "Duplicate screening returned an invalid result."
            )

        if result.decision is DuplicateDecision.DUPLICATE:

            raise ProblemEvidenceChangedError(
                "An existing duplicate Problem was detected."
            )

        if existing_problems and result.semantic_status != "completed":

            raise ProblemCandidateConflictError(
                "Execution duplicate screening did not complete."
            )

        if result.decision is not DuplicateDecision.DISTINCT:

            raise ProblemEvidenceChangedError(
                "The candidate requires renewed duplicate review."
            )

    # ========================================================
    # Execution Authorization and Lock
    # ========================================================

    async def _lock_candidate(
        self,
        *,
        reviewer_id: UUID,
        candidate_id: UUID,
    ) -> tuple[str, ProblemCandidate]:

        await self._access_policy.require_reviewer(
            reviewer_id,
        )

        instance_url = self._access_policy.instance_url

        acquired = await self._repository.try_acquire_execution_lock(
            instance_url=instance_url,
        )

        if not acquired:

            raise ProblemCandidateConflictError(
                "Another Problem execution operation is in progress."
            )

        candidate = await self._repository.get_for_update(
            candidate_id,
            instance_url=instance_url,
        )

        if candidate is None:

            raise ProblemCandidateNotFoundError("Problem candidate not found.")

        await self._access_policy.require_review_decision(
            reviewer_id=reviewer_id,
            submitted_by_id=candidate.submitted_by_id,
        )

        return instance_url, candidate

    # ========================================================
    # Persist Uncertain Creation
    # ========================================================

    async def _record_uncertain_creation(
        self,
        *,
        candidate_id: UUID,
        instance_url: str,
        snapshot: ProblemCreationSnapshot,
    ) -> ProblemExecutionResult:

        try:

            candidate = await self._repository.mark_creation_reconciliation_required(
                candidate_id=candidate_id,
                instance_url=instance_url,
                reason=("Problem creation outcome requires reconciliation."),
            )

            if candidate is None:

                raise ProblemCandidateConflictError(
                    "Execution state changed. Inspect the persisted "
                    "candidate before attempting any further action."
                )

            result = self._to_result(
                candidate,
                snapshot,
            )

            await self._db.commit()

            return result

        except BaseException:

            await self._db.rollback()

            raise

    # ========================================================
    # Execute Approved Candidate
    # ========================================================

    async def _execute_creation(
        self,
        *,
        reviewer_id: UUID,
        candidate_id: UUID,
        expected_snapshot_digest: str,
    ) -> ProblemExecutionResult:
        """
        Create a native Problem only from an authorized,
        approved and revalidated candidate.
        """

        self._validate_expected_digest(
            expected_snapshot_digest,
        )

        # ----------------------------------------------------
        # Phase 1: Lock, validate and commit execution claim
        # ----------------------------------------------------

        try:

            instance_url, candidate = await self._lock_candidate(
                reviewer_id=reviewer_id,
                candidate_id=candidate_id,
            )

            snapshot = self._validate_approved_candidate(
                candidate=candidate,
                expected_snapshot_digest=(expected_snapshot_digest),
            )

            # Repeated requests must not create another Problem.

            if candidate.execution_status in self._CREATED_STATES:

                if not candidate.servicenow_sys_id or not candidate.servicenow_number:

                    raise ProblemCandidateIntegrityError(
                        "Created Problem reference is missing."
                    )

                result = self._to_result(
                    candidate,
                    snapshot,
                )

                await self._db.rollback()

                return result

            if candidate.execution_status is not ProblemExecutionStatus.NOT_STARTED:

                raise ProblemCandidateConflictError(
                    "Candidate execution has already started "
                    "or requires reconciliation."
                )

            if (
                candidate.servicenow_sys_id is not None
                or candidate.servicenow_number is not None
            ):

                raise ProblemCandidateIntegrityError(
                    "Unexpected existing Problem reference."
                )

            if await self._repository.has_unresolved_creation(
                instance_url=instance_url,
            ):

                raise ProblemCandidateConflictError(
                    "Another Problem creation must be reconciled first."
                )

            idempotency_key = candidate.idempotency_key

            # Validate writable fields before committing the claim.

            self._write_service.build_payload(
                snapshot,
                idempotency_key,
            )

            try:

                await asyncio.to_thread(
                    self._validate_current_evidence,
                    snapshot,
                )

            except ProblemEvidenceChangedError as exc:

                stale_candidate = await self._repository.mark_stale(
                    candidate_id=candidate_id,
                    instance_url=instance_url,
                    reason=str(exc),
                )

                if stale_candidate is None:

                    raise ProblemCandidateConflictError(
                        "Candidate state changed during validation."
                    )

                result = self._to_result(
                    stale_candidate,
                    snapshot,
                )

                await self._db.commit()

                return result

            # Recheck permission after external operations.

            await self._access_policy.require_review_decision(
                reviewer_id=reviewer_id,
                submitted_by_id=candidate.submitted_by_id,
            )

            claimed = await self._repository.claim_for_execution(
                candidate_id=candidate_id,
                instance_url=instance_url,
            )

            if claimed is None:

                raise ProblemCandidateConflictError(
                    "Candidate could not be claimed for execution."
                )

            # CRITICAL: commit CREATING state before remote POST.

            await self._db.commit()

        except BaseException:

            await self._db.rollback()

            raise

        # ----------------------------------------------------
        # Phase 2: Perform controlled remote creation
        # ----------------------------------------------------

        try:

            reference = await asyncio.to_thread(
                self._write_service.create_problem,
                snapshot=snapshot,
                idempotency_key=idempotency_key,
            )

            if not isinstance(
                reference,
                ServiceNowProblemReference,
            ) or reference.correlation_id != str(idempotency_key):

                raise ProblemCandidateIntegrityError(
                    "Remote Problem reference could not be verified."
                )

            created_candidate = await self._repository.record_created_problem(
                candidate_id=candidate_id,
                instance_url=instance_url,
                servicenow_sys_id=reference.sys_id,
                servicenow_number=reference.number,
            )

            if created_candidate is None:

                raise ProblemCandidateConflictError(
                    "Created Problem reference could not be persisted."
                )

            result = self._to_result(
                created_candidate,
                snapshot,
            )

            await self._db.commit()

            logger.info(
                "Problem candidate %s created successfully.",
                candidate_id,
            )

            return result

        except asyncio.CancelledError:

            # A worker thread may still be executing remotely.
            # Preserve the committed CREATING state and never
            # automatically retry the creation request.

            await self._db.rollback()

            raise

        except Exception as exc:

            await self._db.rollback()

            logger.warning(
                "Problem creation requires reconciliation. "
                "Candidate: %s. Error type: %s.",
                candidate_id,
                type(exc).__name__,
            )

            return await self._record_uncertain_creation(
                candidate_id=candidate_id,
                instance_url=instance_url,
                snapshot=snapshot,
            )

    # ========================================================
    # Read-Only Remote Creation Reconciliation
    # ========================================================

    async def reconcile_candidate(
        self,
        *,
        reviewer_id: UUID,
        candidate_id: UUID,
        expected_snapshot_digest: str,
    ) -> ProblemExecutionResult:
        """
        Recover a verifiable native Problem from an uncertain
        creation attempt without sending another POST.
        """

        self._validate_expected_digest(
            expected_snapshot_digest,
        )

        try:

            instance_url, candidate = await self._lock_candidate(
                reviewer_id=reviewer_id,
                candidate_id=candidate_id,
            )

            snapshot = self._validate_approved_candidate(
                candidate=candidate,
                expected_snapshot_digest=(expected_snapshot_digest),
            )

            if (
                candidate.execution_status
                is not ProblemExecutionStatus.RECONCILIATION_REQUIRED
            ):

                raise ProblemCandidateConflictError(
                    "Candidate does not require creation reconciliation."
                )

            idempotency_key = candidate.idempotency_key

            reference = await asyncio.to_thread(
                self._write_service.reconcile_problem,
                snapshot=snapshot,
                idempotency_key=idempotency_key,
            )

            # No visible matching Problem is not proof that
            # the previous creation request had no effect.

            if reference is None:

                result = self._to_result(
                    candidate,
                    snapshot,
                )

                await self._db.rollback()

                return result

            if not isinstance(
                reference,
                ServiceNowProblemReference,
            ) or reference.correlation_id != str(idempotency_key):

                raise ProblemCandidateIntegrityError(
                    "Reconciled Problem identity is invalid."
                )

            await self._access_policy.require_review_decision(
                reviewer_id=reviewer_id,
                submitted_by_id=candidate.submitted_by_id,
            )

            updated_candidate = await self._repository.record_created_problem(
                candidate_id=candidate_id,
                instance_url=instance_url,
                servicenow_sys_id=reference.sys_id,
                servicenow_number=reference.number,
            )

            if updated_candidate is None:

                raise ProblemCandidateConflictError(
                    "Reconciled Problem reference could not be saved."
                )

            result = self._to_result(
                updated_candidate,
                snapshot,
            )

            await self._db.commit()

            return result

        except BaseException:

            await self._db.rollback()

            raise

        # ========================================================

    # Link Supporting Incidents
    # ========================================================

    async def link_candidate(
        self,
        *,
        reviewer_id: UUID,
        candidate_id: UUID,
        expected_snapshot_digest: str,
    ) -> ProblemExecutionResult:
        """
        Associate approved supporting incidents with
        the verified native ServiceNow Problem.
        """

        link_service = self._incident_link_service

        if link_service is None:
            raise ProblemCandidateConflictError(
                "Incident linking service is unavailable."
            )

        self._validate_expected_digest(
            expected_snapshot_digest,
        )

        try:

            # ------------------------------------------------
            # Phase 1: Lock and prepare linking
            # ------------------------------------------------

            _, candidate = await self._lock_candidate(
                reviewer_id=reviewer_id,
                candidate_id=candidate_id,
            )

            snapshot = self._validate_approved_candidate(
                candidate=candidate,
                expected_snapshot_digest=expected_snapshot_digest,
            )

            if candidate.execution_status is ProblemExecutionStatus.COMPLETED:

                result = self._to_result(
                    candidate,
                    snapshot,
                )

                await self._db.rollback()

                return result

            if candidate.execution_status not in {
                ProblemExecutionStatus.CREATED,
                ProblemExecutionStatus.LINKING,
                ProblemExecutionStatus.PARTIAL_FAILURE,
            }:
                raise ProblemCandidateConflictError(
                    "A verified Problem must exist before linking."
                )

            if not candidate.servicenow_sys_id or not candidate.servicenow_number:
                raise ProblemCandidateIntegrityError(
                    "Created Problem reference is missing."
                )

            # Verify the existing remote Problem.
            reference = await asyncio.to_thread(
                self._write_service.reconcile_problem,
                snapshot=snapshot,
                idempotency_key=candidate.idempotency_key,
            )

            if (
                reference is None
                or reference.sys_id != candidate.servicenow_sys_id
                or reference.number != candidate.servicenow_number
            ):
                raise ProblemCandidateIntegrityError(
                    "Remote Problem identity could not be verified."
                )

            checkpoints = candidate.incident_link_checkpoints

            if not isinstance(checkpoints, dict):
                raise ProblemCandidateIntegrityError(
                    "Invalid incident linking checkpoints."
                )

            # ------------------------------------------------
            # Phase 2: Prepare original evidence checkpoints
            # ------------------------------------------------

            if not checkpoints:

                if (
                    candidate.execution_status is not ProblemExecutionStatus.CREATED
                    or candidate.linked_incident_sys_ids
                    or candidate.incident_link_errors
                ):
                    raise ProblemCandidateIntegrityError(
                        "Original linking checkpoints are unavailable."
                    )

                incidents = await asyncio.to_thread(
                    self._servicenow_service.get_supporting_incidents,
                    snapshot.supporting_incident_sys_ids,
                    include_record_version=True,
                )

                original_evidence = [
                    {
                        key: value
                        for key, value in incident.items()
                        if key != "sys_mod_count"
                    }
                    for incident in incidents
                ]

                fingerprint = ProblemCreationContract.build_evidence_fingerprint(
                    original_evidence,
                )

                if not compare_digest(
                    fingerprint,
                    snapshot.evidence_fingerprint,
                ):
                    raise ProblemCandidateConflictError(
                        "Supporting incident evidence changed."
                    )

                prepared_checkpoints = {}

                for incident in incidents:

                    if (
                        str(incident.get("state")) not in {"6", "7"}
                        or incident.get("u_created_from") != "fastapi_ai_platform"
                    ):
                        raise ProblemCandidateConflictError(
                            "Supporting incident is no longer eligible."
                        )

                    if link_service.get_problem_reference(incident) is not None:
                        raise ProblemCandidateConflictError(
                            "Supporting incident is already associated."
                        )

                    prepared_checkpoints[incident["sys_id"]] = (
                        link_service.build_checkpoint(
                            incident,
                        )
                    )

                checkpoints = prepared_checkpoints

            expected_ids = set(
                snapshot.supporting_incident_sys_ids,
            )

            if set(checkpoints) != expected_ids:
                raise ProblemCandidateIntegrityError(
                    "Incident checkpoint identity mismatch."
                )

            await self._access_policy.require_review_decision(
                reviewer_id=reviewer_id,
                submitted_by_id=candidate.submitted_by_id,
            )

            candidate.incident_link_checkpoints = checkpoints

            candidate.execution_status = ProblemExecutionStatus.LINKING

            candidate.execution_error = None

            # Persist original evidence before remote updates.
            await self._db.commit()

            # ------------------------------------------------
            # Phase 3: Reacquire execution lock
            # ------------------------------------------------

            _, candidate = await self._lock_candidate(
                reviewer_id=reviewer_id,
                candidate_id=candidate_id,
            )

            snapshot = self._validate_approved_candidate(
                candidate=candidate,
                expected_snapshot_digest=expected_snapshot_digest,
            )

            if candidate.execution_status is ProblemExecutionStatus.COMPLETED:

                result = self._to_result(
                    candidate,
                    snapshot,
                )

                await self._db.rollback()

                return result

            if candidate.execution_status not in {
                ProblemExecutionStatus.LINKING,
                ProblemExecutionStatus.PARTIAL_FAILURE,
            }:
                raise ProblemCandidateConflictError("Incident linking state changed.")

            problem_sys_id = candidate.servicenow_sys_id

            if not problem_sys_id:
                raise ProblemCandidateIntegrityError(
                    "Problem reference is unavailable."
                )

            checkpoints = candidate.incident_link_checkpoints

            if set(checkpoints) != set(
                snapshot.supporting_incident_sys_ids,
            ):
                raise ProblemCandidateIntegrityError(
                    "Incident linking checkpoints changed."
                )

            # ------------------------------------------------
            # Phase 4: Link and verify every incident
            # ------------------------------------------------

            linked_incident_ids: list[str] = []

            link_errors: dict[str, str] = {}

            for incident_sys_id in snapshot.supporting_incident_sys_ids:

                try:

                    await asyncio.to_thread(
                        link_service.link_incident,
                        incident_sys_id=incident_sys_id,
                        problem_sys_id=problem_sys_id,
                        expected_checkpoint=checkpoints[incident_sys_id],
                    )

                    linked_incident_ids.append(
                        incident_sys_id,
                    )

                except (
                    IncidentLinkConflictError,
                    IncidentLinkVerificationError,
                ) as exc:

                    link_errors[incident_sys_id] = str(exc)

                except Exception as exc:

                    logger.warning(
                        "Incident linking failed. " "Incident: %s, Error: %s.",
                        incident_sys_id,
                        type(exc).__name__,
                    )

                    link_errors[incident_sys_id] = (
                        "Incident association could not be verified."
                    )

            # ------------------------------------------------
            # Phase 5: Persist execution outcome
            # ------------------------------------------------

            candidate.linked_incident_sys_ids = sorted(
                linked_incident_ids,
            )

            candidate.incident_link_errors = link_errors

            if not link_errors:

                candidate.execution_status = ProblemExecutionStatus.COMPLETED

                candidate.execution_completed_at = datetime.now(timezone.utc)

                candidate.execution_error = None

            else:

                candidate.execution_status = ProblemExecutionStatus.PARTIAL_FAILURE

                candidate.execution_completed_at = None

                candidate.execution_error = (
                    "One or more incident links could not be verified."
                )

            result = self._to_result(
                candidate,
                snapshot,
            )

            await self._db.commit()

            return result

        except BaseException:

            await self._db.rollback()

            raise

    # ========================================================
    # Route Completed Problem
    # ========================================================

    async def route_candidate(
        self,
        *,
        reviewer_id: UUID,
        candidate_id: UUID,
        expected_snapshot_digest: str,
    ) -> ProblemExecutionResult:
        """
        Route an approved Problem after all supporting incident
        associations have been verified.

        Routing does not change the approved snapshot or create
        another native Problem.
        """

        routing_service = self._routing_service

        if routing_service is None:
            raise ProblemCandidateConflictError(
                "Problem routing service is unavailable."
            )

        self._validate_expected_digest(expected_snapshot_digest)

        try:

            _, candidate = await self._lock_candidate(
                reviewer_id=reviewer_id,
                candidate_id=candidate_id,
            )

            snapshot = self._validate_approved_candidate(
                candidate=candidate,
                expected_snapshot_digest=expected_snapshot_digest,
            )

            if candidate.execution_status is not ProblemExecutionStatus.COMPLETED:
                raise ProblemCandidateConflictError(
                    "Problem execution must complete before routing."
                )

            if not candidate.servicenow_sys_id or not candidate.servicenow_number:
                raise ProblemCandidateIntegrityError(
                    "Verified Problem reference is unavailable."
                )

            if set(candidate.linked_incident_sys_ids) != set(
                snapshot.supporting_incident_sys_ids
            ):
                raise ProblemCandidateIntegrityError(
                    "Supporting incident association is incomplete."
                )

            result = self._to_result(candidate, snapshot)

            await self._access_policy.require_review_decision(
                reviewer_id=reviewer_id,
                submitted_by_id=candidate.submitted_by_id,
            )

            try:

                routing_result = await asyncio.to_thread(
                    routing_service.route,
                    snapshot=snapshot,
                    problem_sys_id=candidate.servicenow_sys_id,
                    problem_number=candidate.servicenow_number,
                    idempotency_key=candidate.idempotency_key,
                )

            except Exception as exc:

                logger.warning(
                    "Problem routing could not be verified. Candidate: %s. Error: %s.",
                    candidate_id,
                    type(exc).__name__,
                )

                routing_result = ProblemRoutingResult(
                    status="failed",
                    error=(
                        "Problem routing could not be verified. "
                        "Inspect current assignment before retrying."
                    ),
                )

            return replace(result, routing=routing_result)

        finally:

            await self._db.rollback()

    # ========================================================
    # End-to-End Candidate Execution
    # ========================================================

    async def execute_candidate(
        self,
        *,
        reviewer_id: UUID,
        candidate_id: UUID,
        expected_snapshot_digest: str,
    ) -> ProblemExecutionResult:
        """
        Create or reuse a verified Problem, link supporting
        incidents and assign operational ownership.
        """

        result = await self._execute_creation(
            reviewer_id=reviewer_id,
            candidate_id=candidate_id,
            expected_snapshot_digest=expected_snapshot_digest,
        )

        if self._incident_link_service is not None and result.execution_status in {
            ProblemExecutionStatus.CREATED,
            ProblemExecutionStatus.LINKING,
            ProblemExecutionStatus.PARTIAL_FAILURE,
        }:

            result = await self.link_candidate(
                reviewer_id=reviewer_id,
                candidate_id=candidate_id,
                expected_snapshot_digest=expected_snapshot_digest,
            )

        if (
            self._routing_service is not None
            and result.execution_status is ProblemExecutionStatus.COMPLETED
        ):

            result = await self.route_candidate(
                reviewer_id=reviewer_id,
                candidate_id=candidate_id,
                expected_snapshot_digest=expected_snapshot_digest,
            )

        return result

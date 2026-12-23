"""
Problem Creation Snapshot Codec

Purpose:
- Serialize immutable Problem creation snapshots.
- Produce JSON-compatible PostgreSQL payloads.
- Generate deterministic snapshot digests.
- Verify persisted snapshot integrity.
- Restore immutable snapshots from stored data.

This module does not:
- Authorize Problem creation.
- Persist approval decisions.
- Replace RCA evidence validation.
- Call ServiceNow APIs.
"""

import hashlib
import hmac
import json
import re
from dataclasses import asdict, dataclass, fields
from typing import Any

from pydantic import TypeAdapter, ValidationError

from app.application.problem.creation_contract import ProblemCreationSnapshot
from app.application.problem.duplicate_review import DuplicateReviewEvidence

# ============================================================
# Snapshot Serialization Configuration
# ============================================================


SNAPSHOT_SCHEMA_VERSION = 1
DUPLICATE_REVIEW_SCHEMA_VERSION = 2

SHA256_PATTERN = re.compile(r"[0-9a-f]{64}")

# Preserve v1 payloads/digests exactly; v2 is used only for residual review.
SNAPSHOT_FIELDS = {
    field.name for field in fields(ProblemCreationSnapshot)
} - {"duplicate_review"}
DUPLICATE_REVIEW_FIELDS = SNAPSHOT_FIELDS | {"duplicate_review"}

SNAPSHOT_ADAPTER = TypeAdapter(ProblemCreationSnapshot)


# ============================================================
# Serialized Snapshot
# ============================================================


@dataclass(frozen=True, slots=True)
class SerializedProblemSnapshot:
    """Container for a JSON-compatible persisted snapshot."""

    snapshot: dict[str, Any]

    snapshot_digest: str

    evidence_fingerprint: str

    snapshot_schema_version: int = SNAPSHOT_SCHEMA_VERSION


# ============================================================
# Problem Snapshot Codec
# ============================================================


class ProblemSnapshotCodec:
    """Serialize and restore trusted Problem creation snapshots."""

    # ========================================================
    # Canonical JSON
    # ========================================================

    @staticmethod
    def _canonical_json(
        value: object,
    ) -> str:
        """Produce deterministic JSON serialization."""

        try:
            return json.dumps(
                value,
                sort_keys=True,
                ensure_ascii=False,
                allow_nan=False,
                separators=(",", ":"),
            )

        except (TypeError, ValueError) as exc:

            raise ValueError("Snapshot contains invalid JSON data.") from exc

    # ========================================================
    # SHA-256 Validation
    # ========================================================

    @staticmethod
    def _validate_digest(
        value: object,
        field: str,
    ) -> str:

        if not isinstance(value, str) or SHA256_PATTERN.fullmatch(value) is None:
            raise ValueError(f"{field} must be a valid SHA-256 digest.")

        return value

    # ========================================================
    # Snapshot Digest
    # ========================================================

    @classmethod
    def _build_digest(
        cls,
        snapshot: dict[str, Any],
        schema_version: int,
    ) -> str:
        """
        Generate a digest covering snapshot contents
        and their serialization schema version.
        """

        envelope = {
            "schema_version": schema_version,
            "snapshot": snapshot,
        }

        serialized = cls._canonical_json(envelope)

        return hashlib.sha256(serialized.encode("utf-8")).hexdigest()

    # ========================================================
    # Snapshot Serialization
    # ========================================================

    @classmethod
    def serialize(
        cls,
        snapshot: ProblemCreationSnapshot,
    ) -> SerializedProblemSnapshot:
        """
        Serialize a server-generated immutable snapshot.

        The input must originate from the trusted creation
        contract, not from a client-provided approval payload.
        """

        if not isinstance(
            snapshot,
            ProblemCreationSnapshot,
        ):
            raise ValueError("Invalid Problem creation snapshot.")

        fingerprint = cls._validate_digest(
            value=snapshot.evidence_fingerprint,
            field="Evidence fingerprint",
        )

        # Convert to independent, JSON-compatible data.
        # This also converts immutable tuples into JSON arrays.

        payload_data = asdict(snapshot)
        schema_version = SNAPSHOT_SCHEMA_VERSION
        if snapshot.duplicate_review is None:
            payload_data.pop("duplicate_review")
        else:
            if not isinstance(snapshot.duplicate_review, DuplicateReviewEvidence):
                raise ValueError("Invalid duplicate review evidence.")
            schema_version = DUPLICATE_REVIEW_SCHEMA_VERSION

        payload: dict[str, Any] = json.loads(cls._canonical_json(payload_data))

        snapshot_digest = cls._build_digest(
            snapshot=payload,
            schema_version=schema_version,
        )

        return SerializedProblemSnapshot(
            snapshot=payload,
            snapshot_digest=snapshot_digest,
            evidence_fingerprint=fingerprint,
            snapshot_schema_version=schema_version,
        )

    # ========================================================
    # Snapshot Deserialization
    # ========================================================

    @classmethod
    def deserialize(
        cls,
        *,
        snapshot: dict[str, Any],
        snapshot_digest: str,
        evidence_fingerprint: str,
        snapshot_schema_version: int,
    ) -> ProblemCreationSnapshot:
        """
        Restore a persisted snapshot after integrity verification.

        This validates the stored representation but does not
        replace current RCA or incident evidence validation.
        """

        # ----------------------------------------------------
        # Schema Version Validation
        # ----------------------------------------------------

        if (
            isinstance(snapshot_schema_version, bool)
            or not isinstance(snapshot_schema_version, int)
            or snapshot_schema_version not in (
                SNAPSHOT_SCHEMA_VERSION, DUPLICATE_REVIEW_SCHEMA_VERSION
            )
        ):
            raise ValueError("Unsupported snapshot schema version.")

        # ----------------------------------------------------
        # Snapshot Structure Validation
        # ----------------------------------------------------

        if not isinstance(snapshot, dict):
            raise ValueError("Persisted snapshot must be a dictionary.")

        expected_fields = (
            DUPLICATE_REVIEW_FIELDS
            if snapshot_schema_version == DUPLICATE_REVIEW_SCHEMA_VERSION
            else SNAPSHOT_FIELDS
        )
        if set(snapshot) != expected_fields:
            raise ValueError(
                "Persisted snapshot contains missing " "or unexpected fields."
            )

        # ----------------------------------------------------
        # Digest Validation
        # ----------------------------------------------------

        expected_digest = cls._validate_digest(
            value=snapshot_digest,
            field="Snapshot digest",
        )

        expected_fingerprint = cls._validate_digest(
            value=evidence_fingerprint,
            field="Evidence fingerprint",
        )

        actual_digest = cls._build_digest(
            snapshot=snapshot,
            schema_version=snapshot_schema_version,
        )

        if not hmac.compare_digest(
            expected_digest,
            actual_digest,
        ):
            raise ValueError("Persisted snapshot failed integrity verification.")

        # ----------------------------------------------------
        # Evidence Fingerprint Consistency
        # ----------------------------------------------------

        stored_fingerprint = cls._validate_digest(
            value=snapshot.get("evidence_fingerprint"),
            field="Stored evidence fingerprint",
        )

        if not hmac.compare_digest(
            expected_fingerprint,
            stored_fingerprint,
        ):
            raise ValueError(
                "Snapshot evidence fingerprint does not match "
                "the persisted evidence fingerprint."
            )

        # ----------------------------------------------------
        # Restore Immutable Snapshot
        # ----------------------------------------------------

        try:

            restored_snapshot = SNAPSHOT_ADAPTER.validate_python(snapshot)

        except ValidationError:

            raise ValueError(
                "Persisted snapshot failed structure validation."
            ) from None

        # ----------------------------------------------------
        # Round-Trip Integrity Verification
        # ----------------------------------------------------

        # Reject representations that change meaning or type
        # through implicit validation or coercion.

        if (
            snapshot_schema_version == DUPLICATE_REVIEW_SCHEMA_VERSION
            and restored_snapshot.duplicate_review is None
        ):
            raise ValueError("Duplicate review evidence is required for schema v2.")

        restored = cls.serialize(restored_snapshot)

        if not hmac.compare_digest(
            restored.snapshot_digest,
            expected_digest,
        ):
            raise ValueError("Persisted snapshot changed during reconstruction.")

        return restored_snapshot

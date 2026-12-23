"""
Problem Snapshot Codec Tests.

Verify deterministic serialization, round-trip
restoration and snapshot integrity checks.
"""

from copy import deepcopy
from dataclasses import replace

import pytest

from app.application.problem.creation_contract import ProblemCreationSnapshot
from app.application.problem.snapshot_codec import ProblemSnapshotCodec

# ============================================================
# Fixtures
# ============================================================


@pytest.fixture
def snapshot():
    return ProblemCreationSnapshot(
        short_description="Database authentication failure",
        description="Recurring database authentication failures.",
        root_cause="Expired database credentials",
        cause_notes="Credential rotation resolved supporting incidents.",
        confidence=0.95,
        supporting_incident_sys_ids=tuple(f"{index:032x}" for index in range(1, 6)),
        minimum_incidents=5,
        evidence_fingerprint="a" * 64,
        category="database",
    )


@pytest.fixture
def serialized(snapshot):
    return ProblemSnapshotCodec.serialize(snapshot)


def restore(serialized, **overrides):
    arguments = {
        "snapshot": serialized.snapshot,
        "snapshot_digest": serialized.snapshot_digest,
        "evidence_fingerprint": serialized.evidence_fingerprint,
        "snapshot_schema_version": (serialized.snapshot_schema_version),
    }

    arguments.update(overrides)

    return ProblemSnapshotCodec.deserialize(
        **arguments,
    )


# ============================================================
# Serialization
# ============================================================


def test_serialization(serialized):
    assert isinstance(serialized.snapshot, dict)

    assert isinstance(
        serialized.snapshot["supporting_incident_sys_ids"],
        list,
    )

    assert len(serialized.snapshot_digest) == 64

    assert serialized.snapshot_schema_version == 1


def test_snapshot_round_trip(snapshot, serialized):
    restored = restore(serialized)

    assert restored == snapshot

    assert isinstance(
        restored.supporting_incident_sys_ids,
        tuple,
    )


def test_deterministic_serialization(snapshot):
    first = ProblemSnapshotCodec.serialize(snapshot)

    second = ProblemSnapshotCodec.serialize(snapshot)

    assert first.snapshot == second.snapshot

    assert first.snapshot_digest == second.snapshot_digest


def test_modified_snapshot_changes_digest(snapshot):
    modified = replace(
        snapshot,
        root_cause="Different root cause",
    )

    original = ProblemSnapshotCodec.serialize(snapshot)

    updated = ProblemSnapshotCodec.serialize(modified)

    assert original.snapshot_digest != updated.snapshot_digest


def test_key_order_does_not_change_integrity(
    snapshot,
    serialized,
):
    reordered = dict(
        reversed(list(serialized.snapshot.items())),
    )

    assert (
        restore(
            serialized,
            snapshot=reordered,
        )
        == snapshot
    )


# ============================================================
# Integrity Verification
# ============================================================


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("short_description", "Modified description"),
        ("root_cause", "Modified root cause"),
        ("cause_notes", "Modified evidence"),
        ("confidence", 0.1),
        ("minimum_incidents", 10),
        ("evidence_fingerprint", "b" * 64),
    ],
)
def test_modified_snapshot_rejected(
    serialized,
    field,
    value,
):
    modified = deepcopy(serialized.snapshot)

    modified[field] = value

    with pytest.raises(ValueError):
        restore(
            serialized,
            snapshot=modified,
        )


def test_modified_incident_ids_rejected(serialized):
    modified = deepcopy(serialized.snapshot)

    modified["supporting_incident_sys_ids"][0] = "f" * 32

    with pytest.raises(ValueError):
        restore(
            serialized,
            snapshot=modified,
        )


def test_missing_snapshot_field_rejected(serialized):
    modified = deepcopy(serialized.snapshot)

    del modified["root_cause"]

    with pytest.raises(ValueError):
        restore(
            serialized,
            snapshot=modified,
        )


def test_unexpected_snapshot_field_rejected(serialized):
    modified = deepcopy(serialized.snapshot)

    modified["unexpected_field"] = "invalid"

    with pytest.raises(ValueError):
        restore(
            serialized,
            snapshot=modified,
        )


@pytest.mark.parametrize(
    "digest",
    [
        "",
        "invalid",
        "b" * 64,
        "g" * 64,
        "a" * 63,
        "a" * 65,
    ],
)
def test_invalid_digest_rejected(serialized, digest):
    with pytest.raises(ValueError):
        restore(
            serialized,
            snapshot_digest=digest,
        )


def test_evidence_fingerprint_mismatch(serialized):
    with pytest.raises(ValueError):
        restore(
            serialized,
            evidence_fingerprint="b" * 64,
        )


@pytest.mark.parametrize(
    "version",
    [
        0,
        2,
        999,
        True,
        "1",
    ],
)
def test_invalid_schema_version(serialized, version):
    with pytest.raises(ValueError):
        restore(
            serialized,
            snapshot_schema_version=version,
        )


def test_invalid_evidence_fingerprint_on_serialization(snapshot):
    invalid = replace(
        snapshot,
        evidence_fingerprint="invalid-fingerprint",
    )

    with pytest.raises(ValueError):
        ProblemSnapshotCodec.serialize(invalid)

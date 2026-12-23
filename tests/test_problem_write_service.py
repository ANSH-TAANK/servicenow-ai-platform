"""Native Problem write adapter and exact evidence retrieval tests.

ServiceNow calls are mocked; this module never modifies a PDI.
"""
from dataclasses import replace
from unittest import TestCase
from unittest.mock import Mock
from uuid import UUID

from app.application.problem.creation_contract import ProblemCreationSnapshot
from app.exceptions.servicenow import ServiceNowAPIError
from app.infrastructure.servicenow.client import ServiceNowClient
from app.infrastructure.servicenow.endpoints import PROBLEM
from app.infrastructure.servicenow.problem_service import ServiceNowProblemService
from app.infrastructure.servicenow.problem_write_service import (
    ProblemCreationUncertainError,
    ProblemWriteVerificationError,
    ServiceNowProblemReference,
    ServiceNowProblemWriteService,
)


KEY = UUID("49e59d90-4d5a-4b96-9687-6cf48ebd2a5c")
PROBLEM_ID = "a" * 32
INCIDENT_IDS = tuple(f"{index:032x}" for index in range(1, 6))


def response(result):
    return Mock(json=Mock(return_value={"result": result}))


class TestProblemWriteService(TestCase):
    def setUp(self):
        self.client = Mock(spec=ServiceNowClient)
        self.service = ServiceNowProblemWriteService(self.client)
        self.snapshot = ProblemCreationSnapshot(
            short_description="Inventory synchronization timeout",
            description="Recurring incident pattern from five incidents.",
            root_cause="Stale DNS cache retained retired endpoint.",
            cause_notes="Resolver cache evidence recorded in all five incidents.",
            workaround="Flush local resolver cache.",
            fix_recommendation="Invalidate caches during endpoint migration.",
            confidence=0.95,
            supporting_incident_sys_ids=INCIDENT_IDS,
            minimum_incidents=5,
            evidence_fingerprint="b" * 64,
        )
        self.payload = self.service.build_payload(self.snapshot, KEY)
        self.record = {
            **self.payload,
            "sys_id": PROBLEM_ID,
            "number": "PRB0012345",
        }
        self.reference = ServiceNowProblemReference(
            sys_id=PROBLEM_ID, number="PRB0012345", correlation_id=str(KEY)
        )

    def create(self):
        return self.service.create_problem(
            snapshot=self.snapshot, idempotency_key=KEY
        )

    def reconcile(self):
        return self.service.reconcile_problem(
            snapshot=self.snapshot, idempotency_key=KEY
        )

    def prepare_success(self):
        self.client.get.side_effect = [
            response([]), response(self.record),
            response([self.record]), response(self.record),
        ]
        self.client.post.return_value = response({
            "sys_id": PROBLEM_ID, "number": "PRB0012345",
        })

    def test_payload_maps_native_problem_fields(self):
        self.assertEqual(self.payload["correlation_id"], str(KEY))
        self.assertEqual(self.payload["state"], "101")
        self.assertIn(self.snapshot.root_cause, self.payload["cause_notes"])
        self.assertIn(self.snapshot.cause_notes, self.payload["cause_notes"])
        self.assertIn(self.snapshot.fix_recommendation, self.payload["fix_notes"])
        self.assertNotIn("category", self.payload)
        self.assertNotIn("cmdb_ci", self.payload)
        self.assertNotIn("business_service", self.payload)
        self.assertNotIn("sys_id", self.payload)
        self.assertNotIn("number", self.payload)
        self.assertNotIn("known_error", self.payload)

    def test_optional_references_mapped(self):
        snapshot = replace(
            self.snapshot,
            category="network",
            configuration_item="c" * 32,
            business_service="d" * 32,
        )
        payload = self.service.build_payload(snapshot, KEY)
        self.assertEqual(payload["category"], "network")
        self.assertEqual(payload["cmdb_ci"], "c" * 32)
        self.assertEqual(payload["business_service"], "d" * 32)

    def test_untrusted_rca_is_escaped_for_html_fields(self):
        snapshot = replace(self.snapshot, cause_notes="<script>alert(1)</script>")
        payload = self.service.build_payload(snapshot, KEY)
        self.assertNotIn("<script>", payload["cause_notes"])
        self.assertIn("&lt;script&gt;", payload["cause_notes"])

    def test_invalid_reference_rejected_before_network(self):
        with self.assertRaises(ValueError):
            self.service.create_problem(
                snapshot=replace(self.snapshot, configuration_item="bad^query"),
                idempotency_key=KEY,
            )
        self.client.get.assert_not_called()
        self.client.post.assert_not_called()

    def test_nil_key_rejected(self):
        with self.assertRaises(ValueError):
            self.service.create_problem(
                snapshot=self.snapshot, idempotency_key=UUID(int=0)
            )
        self.client.get.assert_not_called()
        self.client.post.assert_not_called()

    def test_combined_html_overflow_rejected(self):
        with self.assertRaises(ValueError):
            self.service.build_payload(
                replace(self.snapshot, cause_notes="<" * 20000), KEY
            )
        self.client.post.assert_not_called()

    def test_create_and_verify_one_post(self):
        self.prepare_success()
        self.assertEqual(self.create(), self.reference)
        self.client.post.assert_called_once_with(endpoint=PROBLEM, json=self.payload)
        self.client.patch.assert_not_called()
        self.assertEqual(self.client.get.call_count, 4)

    def test_existing_verified_correlation_reused(self):
        self.client.get.side_effect = [
            response([self.record]), response(self.record)
        ]
        self.assertEqual(self.create(), self.reference)
        self.client.post.assert_not_called()

    def test_correlation_is_exact_and_bounded(self):
        self.client.get.return_value = response([])
        self.assertIsNone(self.service.find_problem_by_correlation(KEY))
        params = self.client.get.call_args.kwargs["params"]
        self.assertEqual(params["sysparm_query"], f"correlation_id={KEY}")
        self.assertEqual(params["sysparm_limit"], "2")
        self.client.post.assert_not_called()

    def test_multiple_matching_correlations_block_post(self):
        self.client.get.return_value = response([
            self.record, dict(self.record, sys_id="f" * 32)
        ])
        with self.assertRaises(ProblemWriteVerificationError):
            self.create()
        self.client.post.assert_not_called()

    def test_wrong_correlation_blocks_post(self):
        self.client.get.return_value = response([
            dict(self.record, correlation_id="other")
        ])
        with self.assertRaises(ProblemWriteVerificationError):
            self.create()
        self.client.post.assert_not_called()

    def test_existing_payload_conflict_blocks_post(self):
        self.client.get.return_value = response([
            dict(self.record, short_description="Unexpected Problem")
        ])
        with self.assertRaises(ProblemWriteVerificationError):
            self.create()
        self.client.post.assert_not_called()

    def test_preflight_failure_never_posts(self):
        self.client.get.side_effect = RuntimeError("Synthetic GET failure")
        with self.assertRaises(RuntimeError):
            self.create()
        self.client.post.assert_not_called()

    def test_post_timeout_requires_reconciliation_without_retry(self):
        self.client.get.return_value = response([])
        self.client.post.side_effect = TimeoutError("Synthetic POST timeout")
        with self.assertRaises(ProblemCreationUncertainError):
            self.create()
        self.client.post.assert_called_once()

    def test_malformed_post_response_is_uncertain(self):
        self.client.get.return_value = response([])
        self.client.post.return_value = response({"number": "PRB0012345"})
        with self.assertRaises(ProblemCreationUncertainError):
            self.create()
        self.client.post.assert_called_once()

    def test_readback_mismatch_is_uncertain(self):
        self.client.get.side_effect = [
            response([]), response(dict(self.record, cause_notes="Different notes"))
        ]
        self.client.post.return_value = response({
            "sys_id": PROBLEM_ID, "number": "PRB0012345"
        })
        with self.assertRaises(ProblemCreationUncertainError):
            self.create()
        self.client.post.assert_called_once()

    def test_readback_missing_correlation_is_uncertain(self):
        record = dict(self.record)
        record.pop("correlation_id")
        self.client.get.side_effect = [response([]), response(record)]
        self.client.post.return_value = response({
            "sys_id": PROBLEM_ID, "number": "PRB0012345"
        })
        with self.assertRaises(ProblemCreationUncertainError):
            self.create()
        self.client.post.assert_called_once()

    def test_reconcile_empty_lookup_never_posts(self):
        self.client.get.return_value = response([])
        self.assertIsNone(self.reconcile())
        self.client.post.assert_not_called()

    def test_reconcile_accepts_benign_html_wrappers(self):
        record = dict(self.record)
        record["cause_notes"] = record["cause_notes"].replace(
            "<p>", "<div>"
        ).replace("</p>", "</div>")
        self.client.get.side_effect = [response([record]), response(record)]
        self.assertEqual(self.reconcile(), self.reference)
        self.client.post.assert_not_called()

    def test_reconcile_rejects_unexpected_html(self):
        record = dict(self.record)
        record["cause_notes"] += "<script></script>"
        self.client.get.return_value = response([record])
        with self.assertRaises(ProblemWriteVerificationError):
            self.reconcile()
        self.client.post.assert_not_called()

    def test_invalid_sys_id_cannot_inject_url(self):
        with self.assertRaises(ValueError):
            self.service.get_problem_by_sys_id("abc/def")
        self.client.get.assert_not_called()


class TestExactExecutionEvidence(TestCase):
    def setUp(self):
        self.client = Mock(spec=ServiceNowClient)
        self.service = ServiceNowProblemService(self.client)
        self.records = [{"sys_id": sys_id} for sys_id in INCIDENT_IDS]

    def test_exact_supporting_incident_retrieval(self):
        self.client.get.return_value = response(list(reversed(self.records)))
        self.assertEqual(
            self.service.get_supporting_incidents(INCIDENT_IDS), self.records
        )
        params = self.client.get.call_args.kwargs["params"]
        self.assertEqual(params["sysparm_query"], "sys_idIN" + ",".join(INCIDENT_IDS))
        self.assertIn("close_notes", params["sysparm_fields"])
        self.assertIn("problem_id", params["sysparm_fields"])
        self.client.post.assert_not_called()

    def test_missing_incident_rejected(self):
        self.client.get.return_value = response(self.records[:-1])
        with self.assertRaises(ServiceNowAPIError):
            self.service.get_supporting_incidents(INCIDENT_IDS)

    def test_unexpected_incident_rejected(self):
        self.client.get.return_value = response([
            *self.records[:-1], {"sys_id": "f" * 32}
        ])
        with self.assertRaises(ServiceNowAPIError):
            self.service.get_supporting_incidents(INCIDENT_IDS)

    def test_duplicate_incident_response_rejected(self):
        self.client.get.return_value = response([*self.records[:-1], self.records[0]])
        with self.assertRaises(ServiceNowAPIError):
            self.service.get_supporting_incidents(INCIDENT_IDS)

    def test_invalid_input_rejected_without_network(self):
        for ids in (
            [], ["bad^ORstate=6"], list(INCIDENT_IDS) + [INCIDENT_IDS[0]]
        ):
            with self.subTest(ids=ids):
                with self.assertRaises(ValueError):
                    self.service.get_supporting_incidents(ids)
        self.client.get.assert_not_called()

    def test_complete_inventory_reads_one_past_limit(self):
        self.service.get_existing_problems = Mock(return_value=self.records)
        self.assertEqual(
            self.service.get_existing_problems_for_execution(), self.records
        )
        self.service.get_existing_problems.assert_called_once_with(
            batch_size=100, max_records=1001
        )

    def test_truncated_inventory_rejected(self):
        self.service.get_existing_problems = Mock(
            return_value=[{"sys_id": f"{n:032x}"} for n in range(1001)]
        )
        with self.assertRaises(ServiceNowAPIError):
            self.service.get_existing_problems_for_execution()

    def test_duplicate_inventory_identity_rejected(self):
        self.service.get_existing_problems = Mock(
            return_value=[self.records[0], self.records[0]]
        )
        with self.assertRaises(ServiceNowAPIError):
            self.service.get_existing_problems_for_execution()

# 06 · Testing & Validation

[![Previous](https://img.shields.io/badge/Previous-AI_Evaluation-475569?style=for-the-badge)](AI_EVALUATION.md)
[![Home](https://img.shields.io/badge/README-475569?style=for-the-badge&logo=github)](../README.md)
[![Next](https://img.shields.io/badge/Next-Design_Decisions-2563EB?style=for-the-badge)](DESIGN_DECISIONS.md)

> The test strategy covers deterministic contracts, authorization, persistence, external-provider adapters and recovery behavior. Live PDI validation is a separate exercise from mocked regression tests.

## Contents

- [Validation snapshot](#validation-snapshot)
- [Test layers](#test-layers)
- [Reproduce the test run](#reproduce-the-test-run)
- [Database isolation](#database-isolation)
- [Regression suite map](#regression-suite-map)
- [Routing coverage](#routing-coverage)
- [PDI acceptance checklist](#pdi-acceptance-checklist)
- [What the evidence does not establish](#what-the-evidence-does-not-establish)

## Validation snapshot

Observed development results from 23 December 2026:

| Check | Result |
| --- | --- |
| Full regression command | python -m pytest tests -q |
| Tests passed | **1,559** |
| Subtests passed | **117** |
| Focused Problem routing | **35 passed** (included in total) |
| Focused routing runtime | 0.63 seconds |
| Recorded full run | 18.40 seconds after credential rotation/configuration checks |
| Python | 3.11.4 |
| Pytest | 9.1.1 |
| PostgreSQL migration | 5ad72112d5e6 (head) |
| Dependency check | No broken requirements found |
| Requirements comparison | Matched pip freeze in the validated virtual environment |
| Remaining warning | One Starlette/httpx TestClient deprecation warning |

These are historical results shared from the developer's Windows environment; this document does not claim a fresh clean-machine execution.

## Test layers

```mermaid
flowchart TB
    Live["Live PDI demonstration<br/>native task and human workflow"]
    Contract["API and integration<br/>dependencies, auth, repository and adapters"]
    Unit["Unit and parameterized tests<br/>validation, parsing, similarity, failure cases"]
    Calibration["Independent AI calibration<br/>labeled synthetic datasets"]
    Unit --> Contract --> Live
    Calibration -. evaluates model behavior .-> Contract
    classDef base fill:#DBEAFE,stroke:#2563EB,color:#172554
    classDef integration fill:#E0E7FF,stroke:#4F46E5,color:#1E1B4B
    classDef live fill:#DCFCE7,stroke:#16A34A,color:#14532D
    classDef experiment fill:#FEF3C7,stroke:#D97706,color:#78350F
    class Unit base
    class Contract integration
    class Live live
    class Calibration experiment
```

| Layer | Typical scope |
| --- | --- |
| Unit | Security helpers, validators, similarity, evidence parser, duplicate decisions |
| Provider contract | Gemini/Ollama response handling with mocks, factory wiring, fallback and errors |
| Repository/integration | Candidate state, snapshots, transactions and persistence operations |
| API | Schemas, authorization, response conversion and business error mapping |
| Execution/recovery | Duplicate prevention, evidence revalidation, uncertain creation and link retries |
| Live PDI | Actual ServiceNow REST, native fields, associations, notifications and workflow |
| Calibration | Separate labeled evaluation scripts, never a replacement for regression tests |

## Reproduce the test run

Work in an isolated development environment. Read [Setup](SETUP_GUIDE.md) first. Before running integration tests, inspect [tests/conftest.py](../tests/conftest.py) and [tests/database.py](../tests/database.py); verify that environment settings resolve to a dedicated test database, not a production or valuable development database. Use mocked external adapters where appropriate.

```powershell
python -m pip check
python -m alembic current
python -m alembic heads
python -m pytest tests -q
```

The reported 1,559 count is for the root `tests/` directory. The project also contains `app/tests/` with application-local tests; do not silently combine these counts.

### Targeted commands

```powershell
python -m pytest tests/test_problem_routing_service.py -v
python -m pytest tests/test_problem_candidate_execution_service.py -v
python -m pytest tests/test_problem_candidate_linking.py -v
python -m pytest tests/test_problem_candidate_approval_service.py -v
python -m pytest tests/test_problem_execution_api.py -v
python -m pytest tests/test_problem_duplicate_review_workflow.py -v
python -m pytest tests/test_causal_evidence.py -v
```

### Useful developer checks

```powershell
python -m py_compile app/application/problem/routing_service.py app/application/problem/execution_service.py app/api/dependencies/problem.py app/api/v1/endpoints/problem.py
git diff --check
python -m pip check
```

Coverage reporting, if desired:

```powershell
python -m pytest tests --cov=app --cov-report=term-missing
```

No actual coverage percentage is asserted because a corresponding coverage report was not supplied. Coverage is useful for locating untested paths, not as proof of model or workflow correctness.

## Database isolation

Earlier repository test hardening introduced an outer async transaction and a test session using savepoint join mode. The fixture permits code under test to call commit/rollback while the outer transaction remains available for teardown rollback.

```mermaid
sequenceDiagram
    autonumber
    participant F as Pytest fixture
    participant C as DB connection
    participant S as Test AsyncSession
    participant Repo as Repository test
    F->>C: Begin outer transaction
    F->>S: Bind connection with create_savepoint
    Repo->>S: Write data
    Repo->>S: commit()
    S->>C: Release session savepoint
    Repo->>S: Read/assert data
    F->>S: Close test session
    F->>C: Roll back outer transaction
    Note over F,C: Teardown also runs when the test fails
```

This protects operations participating in the same fixture-managed connection/transaction. It does not guarantee that unrelated connections, externally committed transactions, PostgreSQL sequences or ServiceNow writes are reverted. Therefore a test database and external mocking remain mandatory safeguards.

The test fixture uses `SessionFactory`, an outer session connection, and `join_transaction_mode="create_savepoint"`. Source: [conftest.py](../tests/conftest.py).

## Regression suite map

This is an organized index to the actual files in the supplied test tree, not a fabricated count per test module.

| Area | Test sources |
| --- | --- |
| Password and JWT | [test_password.py](../tests/test_password.py), [test_jwt.py](../tests/test_jwt.py) |
| Repositories | [test_repositories.py](../tests/test_repositories.py) |
| ServiceNow historical queries | [test_servicenow_problem_service.py](../tests/test_servicenow_problem_service.py) |
| Text and lexical similarity | [test_incident_text_builder.py](../tests/test_incident_text_builder.py), [test_pattern_detector.py](../tests/test_pattern_detector.py) |
| Semantic embeddings | [test_embedding_factory.py](../tests/test_embedding_factory.py), [test_embedding_orchestrator.py](../tests/test_embedding_orchestrator.py), [test_semantic_similarity.py](../tests/test_semantic_similarity.py), [test_gemini_embedding_provider.py](../tests/test_gemini_embedding_provider.py), [test_ollama_embedding_provider.py](../tests/test_ollama_embedding_provider.py) |
| Hybrid and conflicts | [test_hybrid_similarity.py](../tests/test_hybrid_similarity.py), [test_hybrid_similarity_config.py](../tests/test_hybrid_similarity_config.py), [test_hybrid_pattern_detector.py](../tests/test_hybrid_pattern_detector.py), [test_incident_conflict_detector.py](../tests/test_incident_conflict_detector.py), [test_resilient_pattern_detector.py](../tests/test_resilient_pattern_detector.py) |
| Experimental multi-view | [test_multi_view_similarity.py](../tests/test_multi_view_similarity.py), [test_multi_view_pattern_detector.py](../tests/test_multi_view_pattern_detector.py) |
| Causal extraction/grouping | [test_causal_evidence.py](../tests/test_causal_evidence.py), [test_causal_pattern_detector.py](../tests/test_causal_pattern_detector.py), [test_gemini_causal_providers.py](../tests/test_gemini_causal_providers.py), [test_ollama_causal_provider.py](../tests/test_ollama_causal_provider.py) |
| Analysis and duplicates | [test_problem_management_service.py](../tests/test_problem_management_service.py), [test_problem_duplicate_detector.py](../tests/test_problem_duplicate_detector.py), [test_problem_duplicate_review_workflow.py](../tests/test_problem_duplicate_review_workflow.py) |
| Creation and snapshots | [test_problem_creation_contract.py](../tests/test_problem_creation_contract.py), [test_problem_snapshot_codec.py](../tests/test_problem_snapshot_codec.py), [test_problem_snapshot_preparation.py](../tests/test_problem_snapshot_preparation.py) |
| Authorization and review | [test_problem_access_policy.py](../tests/test_problem_access_policy.py), [test_problem_candidate_api.py](../tests/test_problem_candidate_api.py), [test_problem_candidate_approval_service.py](../tests/test_problem_candidate_approval_service.py), [test_problem_candidate_repository.py](../tests/test_problem_candidate_repository.py) |
| Native writes and execution | [test_problem_write_service.py](../tests/test_problem_write_service.py), [test_problem_candidate_execution_service.py](../tests/test_problem_candidate_execution_service.py), [test_problem_execution_api.py](../tests/test_problem_execution_api.py) |
| Incident linking | [test_incident_link_service.py](../tests/test_incident_link_service.py), [test_problem_candidate_linking.py](../tests/test_problem_candidate_linking.py) |
| RCA-based routing | [test_problem_routing_service.py](../tests/test_problem_routing_service.py) |

### Critical invariants to examine

- Unauthorized users, wrong instances and self-review cannot bypass candidate authorization.
- Invalid or stale snapshot/evidence blocks unsafe creation.
- Read-only analysis must not create native Problems.
- Repeated execution returns the verified Problem rather than creating another one.
- Uncertain native creation requires correlation-based verification.
- Existing incident associations must not be overwritten blindly.
- Missing and conflicting evidence does not silently become success.
- Problem routing preserves existing operational assignment and validates read-back.
- Provider and malformed-output failures must not bypass evidence validation.

## Routing coverage

The focused routing run contained 35 passing parameterized cases. The following categories are based on the actual reported test names.

| Behavior | Covered scenarios |
| --- | --- |
| Correct routing | Success; uses documented root cause; highest severity supporting incident |
| Protect native operational state | Already assigned Problem; non-new states 102, 103, 104, 107; independent assignee |
| Safe group/member assignment | Group-only when no eligible agent; member resolution failure; invalid group or agent reference; failed group resolution |
| Valid classification and severity | Unsupported category not written; preserve existing category/severity; invalid impact, urgency and priority rejected |
| Evidence integrity | Missing incident; duplicate response; unrelated problem_id; incorrect state; foreign source; wrong sys_id; duplicate snapshot identifiers |
| Target identity | Mismatched sys_id, number or correlation identifier |
| Concurrency/verification | Changed Problem blocks update; uncertain PATCH recovered by read-back; unverified update/agent assignment requires review |
| External failures | AI failure and initial read failure prevent remote update |

```mermaid
flowchart TD
    Test["Route candidate under test"] --> Pre["Validate target and supporting evidence"]
    Pre -->|Invalid or changed| NoWrite["No unsafe update"]
    Pre -->|Valid| Assign["Propose group / optional assignee"]
    Assign --> Existing{"Existing ownership?"}
    Existing -->|Yes| Preserve["Preserve existing assignment"]
    Existing -->|No| Update["Apply permitted fields"]
    Update --> Check{"Verified read-back?"}
    Check -->|Yes| Result["Return assigned result"]
    Check -->|No| Review["Require review"]
    classDef core fill:#DBEAFE,stroke:#2563EB,color:#172554
    classDef stop fill:#FEE2E2,stroke:#DC2626,color:#7F1D1D
    classDef ok fill:#DCFCE7,stroke:#16A34A,color:#14532D
    classDef caution fill:#FEF3C7,stroke:#D97706,color:#78350F
    class Test,Pre,Assign,Update core
    class NoWrite stop
    class Preserve,Result ok
    class Existing,Check,Review caution
```

## PDI acceptance checklist

The observed live case used five resolved historical incidents with a common stale DNS resolver cache cause, linked to PRB0040003.

| Step | Expected outcome | Recorded observation |
| --- | --- | --- |
| Historical evidence | All eligible records retrieved and cause supported | Five supporting records identified |
| Review | Approved exact candidate with authorized reviewer | Approved |
| Native creation | One verified native Problem | PRB0040003 |
| Association | All five incidents linked | 5/5 |
| Assignment | Group aligned with documented cause | Network Support |
| Individual | Conservative unique active member assigned | Confirmed in native record |
| Severity | Valid source impact/urgency; native priority | 2 / 2 / 3 |
| Repeat execution | Same Problem with no reassignment | already_assigned |
| Human handoff | Notification and authorized record access | Observed |
| Native lifecycle | Human review and state transitions | New → Assess → RCA → Fix → Resolved → Closed |

The resolution notes explicitly marked the workflow as simulated. No actual DNS configuration or worker-node changes were deployed or validated.

## What the evidence does not establish

- 1,559 passing tests are not 1,559 unique end-to-end live ServiceNow scenarios.
- 117 subtests are supplemental cases, not a separate coverage percentage.
- The test pass does not imply 100% code coverage.
- A single PDI scenario does not establish production scalability, resilience under all failures or cross-platform fresh-install reproducibility.
- Native closure in a simulation does not prove technical remediation.
- Experimental AI calibration was not accepted overall; see [AI Evaluation](AI_EVALUATION.md).
- One TestClient deprecation warning remained; treat it as dependency maintenance work rather than inventing a failing regression.

Before a future release, rerun tests after changes, compare migration state, inspect dependency consistency, verify all documentation links and perform the authorized PDI smoke test. Use only controlled lab data and dedicated credentials.

---

[![Previous](https://img.shields.io/badge/Previous-AI_Evaluation-475569?style=for-the-badge)](AI_EVALUATION.md)
[![Home](https://img.shields.io/badge/README-475569?style=for-the-badge&logo=github)](../README.md)
[![Next](https://img.shields.io/badge/Next-Design_Decisions-2563EB?style=for-the-badge)](DESIGN_DECISIONS.md)

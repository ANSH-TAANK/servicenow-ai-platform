# 06 · Testing & Validation

<p align="center">
  <a href="AI_EVALUATION.md"><img src="https://img.shields.io/badge/Previous%3A%20AI%20Evaluation-475569?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik0yMCAxMkg1IE0xMSA2bC02IDYgNiA2Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="28" alt="Previous: AI Evaluation"></a>
  &nbsp;
  <a href="../README.md"><img src="https://img.shields.io/badge/Home-475569?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Im0zIDEwIDktNyA5IDcgTTUgOXYxMmgxNFY5IE0xMCAyMXYtN2g0djciLz48L3N2Zz4%3D&amp;logoColor=white" height="28" alt="Home"></a>
  &nbsp;
  <a href="DESIGN_DECISIONS.md"><img src="https://img.shields.io/badge/Next%3A%20Design%20Decisions-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik00IDEyaDE1IE0xMyA2bDYgNi02IDYiLz48L3N2Zz4%3D&amp;logoColor=white" height="28" alt="Next: Design Decisions"></a>
</p>

The validation strategy covers deterministic rules, authorization, persistence,
external-provider contracts, failure recovery and live ServiceNow integration.

> [!IMPORTANT]
> A passing regression suite demonstrates the behavior exercised by its tests.
> Live model calibration and native ServiceNow PDI validation are separate
> evidence sources. Neither unit-test counts nor a simulated native Problem
> closure constitute a general AI accuracy or production-readiness claim.

## Contents

<p align="left">
  <a href="#validation-snapshot"><img src="https://img.shields.io/badge/Validation%20snapshot-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxjaXJjbGUgY3g9IjEyIiBjeT0iMTIiIHI9IjkiLz48cGF0aCBkPSJtOCAxMiAzIDMgNS02Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="24" alt="Validation snapshot"></a>
  &nbsp;
  <a href="#test-layers"><img src="https://img.shields.io/badge/Test%20layers-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Im0xMiAzIDEwIDUtMTAgNUwyIDh6IE0yIDEybDEwIDUgMTAtNSBNMiAxNmwxMCA1IDEwLTUiLz48L3N2Zz4%3D&amp;logoColor=white" height="24" alt="Test layers"></a>
  &nbsp;
  <a href="#reproduce-the-test-run"><img src="https://img.shields.io/badge/Reproduce%20the%20test%20run-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Im04IDYtNiA2IDYgNiBtOC0xMiA2IDYtNiA2IE0xNCA0bC00IDE2Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="24" alt="Reproduce the test run"></a>
</p>

<p align="left">
  <a href="#database-isolation"><img src="https://img.shields.io/badge/Database%20isolation-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxlbGxpcHNlIGN4PSIxMiIgY3k9IjYiIHJ4PSI4IiByeT0iMyIvPjxwYXRoIGQ9Ik00IDZ2MTJjMCAxLjcgMy42IDMgOCAzczgtMS4zIDgtM1Y2IE00IDEyYzAgMS43IDMuNiAzIDggM3M4LTEuMyA4LTMiLz48L3N2Zz4%3D&amp;logoColor=white" height="24" alt="Database isolation"></a>
  &nbsp;
  <a href="#regression-suite-map"><img src="https://img.shields.io/badge/Regression%20suite%20map-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxyZWN0IHg9IjQiIHk9IjQiIHdpZHRoPSIxNiIgaGVpZ2h0PSIxNiIgcng9IjIiLz48cGF0aCBkPSJNOCA5aDggTTggMTNoOCBNOCAxN2g1Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="24" alt="Regression suite map"></a>
  &nbsp;
  <a href="#routing-coverage"><img src="https://img.shields.io/badge/Routing%20coverage-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxyZWN0IHg9IjgiIHk9IjIiIHdpZHRoPSI4IiBoZWlnaHQ9IjYiIHJ4PSIxIi8%2BPHJlY3QgeD0iMiIgeT0iMTYiIHdpZHRoPSI4IiBoZWlnaHQ9IjYiIHJ4PSIxIi8%2BPHJlY3QgeD0iMTQiIHk9IjE2IiB3aWR0aD0iOCIgaGVpZ2h0PSI2IiByeD0iMSIvPjxwYXRoIGQ9Ik0xMiA4djRINnY0IE0xMiAxMmg2djQiLz48L3N2Zz4%3D&amp;logoColor=white" height="24" alt="Routing coverage"></a>
</p>

<p align="left">
  <a href="#pdi-acceptance-checklist"><img src="https://img.shields.io/badge/PDI%20acceptance%20checklist-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxyZWN0IHg9IjQiIHk9IjMiIHdpZHRoPSIxNiIgaGVpZ2h0PSIxOCIgcng9IjIiLz48cGF0aCBkPSJNOCA4aDggTTggMTJoNSBNOCAxNmwyIDIgNC00Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="24" alt="PDI acceptance checklist"></a>
  &nbsp;
  <a href="#what-the-evidence-does-not-establish"><img src="https://img.shields.io/badge/Evidence%20limitations-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Im0xMiAzIDEwIDE4SDJ6IE0xMiAxMHY0IE0xMiAxN2guMDEiLz48L3N2Zz4%3D&amp;logoColor=white" height="24" alt="Evidence limitations"></a>
</p>

---

## Validation snapshot

Latest full regression run: **25 December 2026**, after removing 28 empty placeholder modules. The earlier migration, dependency and focused routing checks were recorded on 23 December 2026.

| Check | Result |
| --- | --- |
| Full regression command | python -m pytest tests -q |
| Tests passed | **1,619** |
| Subtests passed | **147** |
| Focused Problem routing | **35 passed** (included in total) |
| Focused routing runtime (23 Dec) | 0.63 seconds |
| Approval decision email suite (24 Dec) | **12 passed** (included in total), 0.37 seconds |
| Recorded full regression runtime (25 Dec) | 19.61 seconds |
| Focused session/enumeration/OTP/JWT tests | **26 passed**, 3.81 seconds (included in total) |
| Python | 3.11.4 |
| Pytest | 9.1.1 |
| PostgreSQL migration (fresh and existing database upgrades) | b7e1c2d3f4a5 (head); Alembic check clean |
| Dependency check after upgrades | No broken requirements found |
| Requirements comparison | 78 runtime and 25 development-only pins; all 103 tested versions preserved |
| Dependency audit | 0 known vulnerabilities reported by pip-audit for pinned requirements (1-2 Jan 2027); previously 97 reported entries |
| Dependency upgrade regression (2 Jan 2027) | 1,619 tests and 147 subtests passed in 18.05 seconds; one existing deprecation warning |
| Remaining warning | One Starlette/httpx TestClient deprecation warning |
| Test runner environment | Windows, virtual environment; pytest-asyncio, AnyIO and pytest-cov plugins |

### Captured terminal result

The following extracts reproduce the developer's recorded validation output
from December 23–25, 2026, with local paths omitted:

```text
================================= 35 passed in 0.63s =================================

12 passed in 0.37s

26 passed, 1 warning in 3.81s

1619 passed, 1 warning, 147 subtests passed in 19.61s
```

```text
c84a21e9b6d7 (head)
```

The current migration head was subsequently verified as `b7e1c2d3f4a5` on 1 January 2027.

The 35 focused routing cases, 12 focused approval decision email tests and 26 focused session/enumeration/OTP/JWT tests are included in the 1,619-test regression result,
not added to it. Subtests are reported separately by the runner. Timings are
observed local run durations, not latency benchmarks.


These are historical results shared from the developer's Windows environment.
This document does not claim a fresh clean-machine execution or new coverage
measurement.

---

## Test layers

```mermaid
flowchart TB
    Live["Live PDI demonstration<br/>native task and human workflow"]
    Contract["API and integration<br/>dependencies, auth, repository and adapters"]
    Unit["Unit and parameterized tests<br/>validation, parsing, similarity, failure cases"]
    Calibration["Independent AI calibration<br/>labeled synthetic datasets"]
    Unit --> Contract --> Live
    Calibration -. evaluates model behavior .-> Contract
    classDef base fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    classDef integration fill:#E0E7FF,stroke:#4F46E5,color:#1E1B4B,stroke-width:2px
    classDef live fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    classDef experiment fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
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

### Trust boundaries during validation

| Dependency | Automated test approach | Separate live validation |
| --- | --- | --- |
| PostgreSQL | Dedicated test database and fixture-managed transactions | Migration and local database configuration checks |
| ServiceNow REST | Mock remote outcomes in deterministic tests where appropriate | Explicitly authorized PDI smoke test |
| Gemini and Ollama | Mock responses, malformed output and provider failures in contract tests | Labeled calibration with configured models |
| Email and callbacks | Test application contracts and permitted delivery behavior | Controlled development destination and authenticated integration |

These are testing boundaries and recommendations; the existence of a test module
does not imply that every listed external scenario is live-tested or that all
external dependencies are mocked by default.

---

## Reproduce the test run

### Preflight

Work in an isolated development environment. Read [Setup Guide](SETUP_GUIDE.md)
first. Before running integration tests, inspect [tests/conftest.py](../tests/conftest.py),
[tests/database.py](../tests/database.py) and the project's actual settings.

> [!CAUTION]
> Verify that the resolved database and integration settings target a dedicated
> disposable test environment, not production or a valuable development database.
> A file named `.env.test` does not isolate the tests unless the application
> explicitly loads it. Do not assume environment isolation from the filename.
> Use mocked external adapters or an explicitly authorized lab instance as appropriate.

- Confirm the active Python interpreter and virtual environment.
- Verify the effective database configuration without printing credentials.
- Confirm the required schema exists in the intended test database.
- Ensure external service tests cannot write to an unauthorized instance.
- Keep environment files, secrets and raw private incident evidence out of Git.

### Run the regression suite

```powershell
python --version
python -m pip check
python -m alembic current
python -m alembic heads
python -m pytest tests -q
```

The reported 1,619 count is for the root `tests/` directory. Empty application-local test placeholders were removed; package markers were retained. Alembic's current revision and heads should correspond to the
intended test schema; see [migrations](../alembic/versions/) for the ordered
revision history.

```mermaid
flowchart TD
    Env["Verify isolated environment"] --> DB["Confirm test database and migrations"]
    DB --> Collect["Collect and run targeted tests"]
    Collect --> Full["Run root regression suite"]
    Full --> Pass{"Unexpected test failures?"}
    Pass -->|"Yes"| Fix["Investigate, fix and rerun"]
    Fix --> Collect
    Pass -->|"No"| Evidence["Record counts, warnings and run details"]
    Evidence --> PDI["Authorized separate PDI smoke test"]

    classDef setup fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    classDef check fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef result fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    classDef stop fill:#FEE2E2,stroke:#DC2626,color:#7F1D1D,stroke-width:2px
    class Env,DB,Collect,Full setup
    class Pass,PDI check
    class Evidence result
    class Fix stop
```

This is a recommended local validation sequence, not an implemented CI/CD
pipeline.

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
python -m pytest tests --collect-only -q
python -m pytest tests -q -x
python -m pytest tests/test_problem_routing_service.py -vv
```

| Option | Purpose |
| --- | --- |
| `--collect-only` | Inspect which cases are collected without executing their test bodies |
| `-x` | Stop on the first failing test |
| `-v` / `-vv` | Inspect individual case names and more detailed output |
| `-q` | Concise regression summary |

```powershell
python -m py_compile app/application/problem/routing_service.py app/application/problem/execution_service.py app/api/dependencies/problem.py app/api/v1/endpoints/problem.py
git diff --check
python -m pip check
```

These check syntax, whitespace and installed dependency consistency. A
successful result does not replace exercising the application behavior.

Coverage reporting, if desired:

```powershell
python -m pytest tests --cov=app --cov-report=term-missing
```

No actual coverage percentage is asserted because a corresponding coverage report
was not supplied. Coverage is useful for locating untested paths, not as proof
of model or workflow correctness.

### Record a regression run

After confirming the isolated environment, the following optional PowerShell
command captures the run to a local text file while retaining console output:

```powershell
python -m pytest tests -q 2>&1 | Tee-Object -FilePath pytest-results.local.txt
```

Inspect the pytest exit code and result summary. Keep the log local until
redacted; it may contain paths, exception details or integration identifiers.
Record the tested commit, interpreter, migration revision, pass/fail counts and
warnings with the result.

---

## Database isolation

Earlier repository test hardening introduced an outer async transaction and a
test session using savepoint join mode. The fixture permits repository code
under test to call commit/rollback while the outer transaction remains available
for teardown rollback.

### Why an ordinary session rollback is insufficient

A repository may call `session.commit()` as part of normal behavior. Once a
transaction has been committed to the database, merely rolling back a later
transaction cannot undo that earlier commit. Repeated tests can then collide
with persistent records or unique values.

The fixture instead binds the test session to the outer session's connection
and uses `join_transaction_mode="create_savepoint"`. Repository-level session
commits release the session's savepoint, rather than committing the enclosing
transaction. The outer transaction remains available for teardown rollback.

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

### Fixture implementation

The relevant body of the supplied [conftest.py](../tests/conftest.py) fixture is:

```python
async with SessionFactory() as outer_session:
    connection = await outer_session.connection()

    try:
        async with SessionFactory(
            bind=connection,
            join_transaction_mode="create_savepoint",
        ) as session:
            yield session
    finally:
        await outer_session.rollback()
```

The inner test session closes before the outer rollback, including on test
failure. The fixture is asynchronous and uses the existing session factory
rather than creating a new pool for each test.

| Scope | Isolation behavior |
| --- | --- |
| Repository write through the fixture-managed connection | Enclosed by the outer test transaction |
| Session commit/rollback | Managed using session savepoints |
| Test teardown | Outer rollback removes participating uncommitted database changes |
| Independent connection or external API write | Not reverted by this fixture |
| Sequence advancement | Not guaranteed to be rolled back |

This limitation is why transaction isolation is an additional safeguard, not
a substitute for a dedicated test database and isolation of external writes.

---

## Regression suite map

This is an organized index to the actual files in the supplied test tree, not a fabricated count per test module.

| Area | Test sources |
| --- | --- |
| Password and JWT | [test_password.py](../tests/test_password.py), [test_jwt.py](../tests/test_jwt.py) |
| Phase 1 security | [access](../tests/test_security_phase1_access.py), [boundaries](../tests/test_security_phase1_boundaries.py) |
| Phase 2 security | [OTP](../tests/test_security_phase2_otp.py), [rate limits](../tests/test_security_phase2_rate_limits.py) |
| Phase 3 security | [sessions](../tests/test_security_phase3_sessions.py), [enumeration](../tests/test_security_phase3_enumeration.py) |
| Manual access decision emails | [test_approval_decision_email.py](../tests/test_approval_decision_email.py) |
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

### Creation and recovery coverage

The separately recorded December 22, 2026 focused execution run collected 29
passing cases in 1.63 seconds at that earlier revision. The reported test names
include the following high-risk scenarios:

| Test scenario | Expected contract |
| --- | --- |
| `test_self_execution_denied` | Disallow self-execution in the reviewer-governed path |
| `test_permissions_rechecked_before_claim` | Recheck permissions before claiming work |
| `test_tampered_snapshot_rejected` | Block an invalid immutable snapshot |
| `test_execution_claim_committed_before_remote_write` | Persist execution claim before remote creation |
| `test_claim_commit_failure_prevents_remote_write` | Do not issue remote creation if claim persistence fails |
| `test_changed_incident_evidence_marks_candidate_stale` | Block execution of stale reviewed evidence |
| `test_new_duplicate_marks_candidate_stale` | Prevent duplicate creation after inventory changes |
| `test_creation_persistence_failure_requires_reconciliation` | Preserve uncertain state when native creation cannot be safely persisted |
| `test_repeated_execution_reuses_persisted_result` | Reuse verified result rather than create a second Problem |
| `test_reconcile_existing_remote_problem` | Verify and recover existing native identity |
| `test_empty_reconciliation_remains_uncertain` | Treat absent remote match as unresolved rather than proof of no write |

Source: [test_problem_candidate_execution_service.py](../tests/test_problem_candidate_execution_service.py).
These are historical examples within the suite's development; the 29-case result
is not a separate addition to the final test count.

```mermaid
flowchart TD
    A["Approved candidate under test"] --> P{"Valid policy and evidence?"}
    P -->|"No"| Block["Assert creation blocked"]
    P -->|"Yes"| Claim{"Durable claim saved?"}
    Claim -->|"No"| Block
    Claim -->|"Yes"| Remote["Simulate ServiceNow creation"]
    Remote --> O{"Remote identity verified?"}
    O -->|"Yes"| C["Assert verified native reference"]
    O -->|"Uncertain"| R["Assert recoverable uncertain state"]
    R --> Lookup{"Reconciliation verifies existing record?"}
    Lookup -->|"Yes"| C
    Lookup -->|"No"| Hold["Assert uncertainty preserved"]
    C --> Repeat["Repeat execution: verify existing result reused"]

    classDef base fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    classDef warn fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef pass fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    classDef stop fill:#FEE2E2,stroke:#DC2626,color:#7F1D1D,stroke-width:2px
    class A,Remote base
    class P,Claim,O,R,Lookup warn
    class C,Repeat pass
    class Block,Hold stop
```

Separate association tests exercise the linking boundary and checkpoint
recovery, while routing tests exercise the native assignment boundary. See
[test_incident_link_service.py](../tests/test_incident_link_service.py) and
[test_problem_candidate_linking.py](../tests/test_problem_candidate_linking.py).
This is not proof of a globally atomic transaction across PostgreSQL and
ServiceNow.

---

## Routing coverage

The focused routing run collected 35 passing cases, including parameterized
cases. The following categories are based on the actual reported test names
from December 23, 2026.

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
    Pre -->|Valid| Existing{"Existing ownership?"}
    Existing -->|Yes| Preserve["Preserve existing assignment"]
    Existing -->|No| Assign["Propose group / optional assignee"]
    Assign --> Update["Apply permitted fields"]
    Update --> Check{"Verified read-back?"}
    Check -->|Yes| Result["Return assigned result"]
    Check -->|No| Review["Require review"]
    classDef core fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    classDef stop fill:#FEE2E2,stroke:#DC2626,color:#7F1D1D,stroke-width:2px
    classDef ok fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    classDef caution fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    class Test,Pre,Assign,Update core
    class NoWrite stop
    class Preserve,Result ok
    class Existing,Check,Review caution
```

### Targeted routing assertions

The following representative cases can be selected using their exact reported
test names:

```powershell
python -m pytest tests/test_problem_routing_service.py::test_routing_uses_documented_root_cause -v
python -m pytest tests/test_problem_routing_service.py::test_changed_problem_blocks_remote_update -v
python -m pytest tests/test_problem_routing_service.py::test_uncertain_patch_recovered_by_readback -v
python -m pytest tests/test_problem_routing_service.py::test_unverified_agent_assignment_requires_review -v
python -m pytest tests/test_problem_routing_service.py::test_ai_failure_prevents_remote_update -v
```

The automated result demonstrates that the exercised success and failure
contracts passed; it does not imply every future remote update succeeds.

---

### Manual approval decision email coverage

```powershell
python -m pytest tests/test_approval_decision_email.py -v
```

| Assertion | Coverage |
| --- | --- |
| Approved and rejected notifications | Correct template and persisted recipient; attempted after commit |
| Repeat processed callback | No duplicate send; decision validation rejects repeat |
| Commit failure | No notification attempted |
| Provider, result, factory and recipient errors | Committed decision preserved |
| Missing reason / recipient | Neutral reason text or skipped notification |
| HTML safety | Escaped untrusted rejection reason in rendered output |
| Compatibility | Direct service construction without an email factory continues working |

The 12 tests passed in 0.37 seconds on 24 December 2026. These are focused
software tests with mocked dependencies; concurrent real-database callbacks
and exactly-once email delivery were not established by this suite.

The live PDI smoke test delivered the approved email for APR0001132 and the
rejected email for APR0001133. See [Workflows — Transactional email
notifications](WORKFLOWS.md#transactional-email-notifications) for screenshots.
The previous Problem lifecycle evidence remains a separate 23 December
demonstration.

## Security hardening validation

The staged security work was tested incrementally against the local development environment and dedicated PostgreSQL test setup. The final recorded run after empty-file removal passed 1,619 tests and 147 subtests.

| Validation area | Recorded evidence |
| --- | --- |
| Identity and access | Unauthenticated access request denied; mismatched account email returned 403; valid request created a native approval, callback processed successfully |
| Identity auto-approval | Exact eligible ServiceNow user lookup, token acquisition and successful incident creation |
| OTP abuse protection | Repeated incorrect codes returned 400, then 429 at the fifth failure; eligible resend and new-code verification succeeded |
| Login rate limit | HTTP 429 observed |
| Session rotation | Refresh returned 200 and changed token IDs while preserving session ID and absolute expiry |
| Logout | 200; subsequent protected request 401 |
| Refresh replay | Reusing original refresh token and subsequently trying rotated token both returned 401 |
| Database concurrency | Independent PostgreSQL session test serialized concurrent refreshes and revoked the replayed session family |
| Email rendering | Escaping and non-recursive substitution tests passed; shared title-removal regression tests passed |
| Cleanup | 28 zero-byte placeholders removed; no regression test failures |

Run the relevant focused suites:

```powershell
python -m pytest tests/test_security_phase1_access.py tests/test_security_phase1_boundaries.py -q
python -m pytest tests/test_security_phase2_otp.py tests/test_security_phase2_rate_limits.py -q
python -m pytest tests/test_security_phase3_sessions.py tests/test_security_phase3_enumeration.py tests/test_security_phase2_otp.py tests/test_jwt.py -q
```

The parallel refresh test uses separate committed sessions and cleans up its unique test user. Always use an isolated test database. The application-level validations are not a penetration test; the dependency audit did report unresolved advisories. Do not include live token values or real email verification codes in test evidence.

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

> [!IMPORTANT]
> The resolution notes explicitly marked the workflow as simulated. No actual
> DNS configuration or worker-node changes were deployed or validated. The
> native resolution code and Closed state describe the lab workflow, not proof
> of a production infrastructure fix.

For the native Problem, RCA, associated incidents and lifecycle screenshots,
see [Workflows — Native Problem lifecycle](WORKFLOWS.md#native-problem-lifecycle).
The PDI acceptance checklist is based on one documented scenario, not a
population-level production benchmark.

---

## What the evidence does not establish

- 1,619 passing tests are not 1,619 unique end-to-end live ServiceNow scenarios.
- 147 subtests are supplemental cases, not a separate coverage percentage.
- The test pass does not imply 100% code coverage.
- A single PDI scenario does not establish production scalability, resilience under all failures or cross-platform fresh-install reproducibility.
- Native closure in a simulation does not prove technical remediation.
- Experimental AI calibration was not accepted overall; see [AI Evaluation](AI_EVALUATION.md).
- One TestClient deprecation warning remained; treat it as dependency maintenance work rather than inventing a failing regression.

### Release validation checklist

The following is a recommended manual checklist for subsequent releases,
not an assertion that continuous integration or deployment automation exists.

- [ ] Verify dedicated test database and safe external-service configuration.
- [ ] Confirm dependencies resolve consistently and migrations match the intended schema.
- [ ] Run focused tests for changed functionality.
- [ ] Run the full root regression suite and record counts, warnings and outcomes.
- [ ] Inspect coverage gaps separately, when a report is available.
- [ ] Repeat the authorized PDI smoke test for modified native workflows.
- [ ] Verify documentation navigation, screenshots and source links.
- [ ] Confirm no secrets, tokens, unredacted records or private environment files are staged.

Use only controlled lab data and dedicated credentials. Continue to
[Design Decisions](DESIGN_DECISIONS.md) to understand the architectural
trade-offs and remaining engineering boundaries.

---

<p align="center">
  <a href="AI_EVALUATION.md"><img src="https://img.shields.io/badge/Previous%3A%20AI%20Evaluation-475569?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik0yMCAxMkg1IE0xMSA2bC02IDYgNiA2Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="28" alt="Previous: AI Evaluation"></a>
  &nbsp;
  <a href="../README.md"><img src="https://img.shields.io/badge/Home-475569?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Im0zIDEwIDktNyA5IDcgTTUgOXYxMmgxNFY5IE0xMCAyMXYtN2g0djciLz48L3N2Zz4%3D&amp;logoColor=white" height="28" alt="Home"></a>
  &nbsp;
  <a href="DESIGN_DECISIONS.md"><img src="https://img.shields.io/badge/Next%3A%20Design%20Decisions-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik00IDEyaDE1IE0xMyA2bDYgNi02IDYiLz48L3N2Zz4%3D&amp;logoColor=white" height="28" alt="Next: Design Decisions"></a>
</p>

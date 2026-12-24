# 07 · Engineering Design Decisions

<p align="center">
  <a href="TESTING.md"><img src="https://img.shields.io/badge/Previous%3A%20Testing-475569?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik0yMCAxMkg1IE0xMSA2bC02IDYgNiA2Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="28" alt="Previous: Testing"></a>
  &nbsp;
  <a href="../README.md"><img src="https://img.shields.io/badge/Home-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Im0zIDEwIDktNyA5IDcgTTUgOXYxMmgxNFY5IE0xMCAyMXYtN2g0djciLz48L3N2Zz4%3D&amp;logoColor=white" height="28" alt="Home"></a>
</p>

This chapter records the engineering decisions behind the platform: what
problem each decision solves, why the chosen approach fits, what alternatives
could be used, and what costs or residual risks remain.

> [!NOTE]
> These architecture decision records (ADRs) are retrospective explanations of
> implemented design choices. Alternatives are engineering comparisons, not
> claims of formal benchmarks or historical evaluations. The demonstrated
> milestone is a development/PDI workflow, not a production certification.

## Contents

<p align="left">
  <a href="#decision-summary"><img src="https://img.shields.io/badge/Decision%20summary-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Im0xMiAzIDEwIDUtMTAgNUwyIDh6IE0yIDEybDEwIDUgMTAtNSBNMiAxNmwxMCA1IDEwLTUiLz48L3N2Zz4%3D&amp;logoColor=white" height="24" alt="Decision summary"></a>
  &nbsp;
  <a href="#reliability-and-data-consistency"><img src="https://img.shields.io/badge/Reliability%20and%20consistency-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxlbGxpcHNlIGN4PSIxMiIgY3k9IjUiIHJ4PSI4IiByeT0iMyIvPjxwYXRoIGQ9Ik00IDV2MTRjMCA0IDE2IDQgMTYgMFY1IE00IDEyYzAgNCAxNiA0IDE2IDAiLz48L3N2Zz4%3D&amp;logoColor=white" height="24" alt="Reliability and consistency"></a>
  &nbsp;
  <a href="#ai-governance-and-evaluation"><img src="https://img.shields.io/badge/AI%20governance-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Im0xMiAyIDIuOCA3LjJMMjIgMTJsLTcuMiAyLjhMMTIgMjJsLTIuOC03LjJMMiAxMmw3LjItMi44eiIvPjwvc3ZnPg%3D%3D&amp;logoColor=white" height="24" alt="AI governance"></a>
</p>

<p align="left">
  <a href="#security-and-operational-boundaries"><img src="https://img.shields.io/badge/Security%20boundaries-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik0xMiAyIDMgNnY2YzAgNSA0IDggOSAxMCA1LTIgOS01IDktMTBWNnogTTggMTJsMyAzIDUtNiIvPjwvc3ZnPg%3D%3D&amp;logoColor=white" height="24" alt="Security boundaries"></a>
  &nbsp;
  <a href="#known-risks-and-next-steps"><img src="https://img.shields.io/badge/Risks%20and%20next%20steps-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Im0xMiAzIDEwIDE4SDJ6IE0xMiAxMHY0IE0xMiAxN2guMDEiLz48L3N2Zz4%3D&amp;logoColor=white" height="24" alt="Risks and next steps"></a>
  &nbsp;
  <a href="#project-walkthrough-for-interviews"><img src="https://img.shields.io/badge/Interview%20walkthrough-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxyZWN0IHg9IjQiIHk9IjMiIHdpZHRoPSIxNiIgaGVpZ2h0PSIxOCIgcng9IjIiLz48cGF0aCBkPSJNOCA4aDggTTggMTJoNSBNOCAxNmwyIDIgNC00Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="24" alt="Interview walkthrough"></a>
</p>

## Decision summary

| ADR | Decision | Primary benefit | Trade-off |
| --- | --- | --- | --- |
| 001 | Modular FastAPI backend | Typed endpoints and service decomposition | More files and mapping layers |
| 002 | PostgreSQL + SQLAlchemy async + Alembic | Durable relational state and explicit schema history | Database and migration management |
| 003 | ServiceNow as authoritative ITSM system | Native workflow, SLA, assignment and audit | Dependence on instance configuration |
| 004 | Provider abstraction and fallback | Resilience to unavailable inference providers | Provider variability and operational complexity |
| 005 | Evidence-driven recurrence detection | More meaningful Problem groups than symptom matching alone | Incomplete metadata and model uncertainty |
| 006 | Human-governed immutable candidate | Review reproducibility and separation of duties | Additional approval latency |
| 007 | Persist claim before external creation | Recoverable ambiguous outcomes | No atomic distributed transaction |
| 008 | Checkpointed incident association | Resume partial linking safely | Persistent progress/state complexity |
| 009 | Conservative cause-based routing | Preserve ownership and avoid arbitrary allocation | Multiple agents may need manual assignment |
| 010 | Explicit instance-scoped authorization | Limit privileged task-management operations | Manual allowlist administration |
| 011 | Native notifications and post-commit platform email | Reuse operational ServiceNow capabilities; preserve committed access decisions | Depends on configured channels and best-effort delivery |
| 012 | Transactional test isolation | Repeatable repository tests | Fixture boundaries, dedicated database required |
| 013 | Persistent abuse controls and JWT sessions | Revocable sessions and persisted attempt limits | Database access, client refresh coordination |

### Architectural boundaries

| Question | Owner |
| --- | --- |
| Who authenticates platform users and stores approval/candidate state? | FastAPI application and PostgreSQL |
| Who suggests classification, recurring causes and remediation? | AI providers and application decision pipelines |
| Who validates evidence, permissions and write eligibility? | Deterministic application services and native authorization |
| Who owns native incidents, Problem records, SLAs and operational assignments? | ServiceNow |
| Who approves or rejects a proposed Problem and manages its native lifecycle? | Authorized reviewers and responsible ServiceNow personnel |

These boundaries distinguish model recommendations from actual authority and
avoid treating either PostgreSQL or an AI provider as the ITSM system of record.

## Reliability and data consistency

### ADR-001 · Modular FastAPI and Clean Architecture-inspired layers

**Context.** The backend grew from incident creation to auth, approvals, identity, notifications and governed Problem execution. Putting all transport, business logic and external calls in route handlers would make extension and isolated testing harder.

**Decision.** Keep versioned HTTP endpoints/dependencies, application use cases, domain contracts, infrastructure adapters and core security/configuration distinct. Use injectable providers and repositories where suitable.

**Rationale.** FastAPI offers typed request/response models, validation, dependency injection and generated OpenAPI. The framework does not prescribe a database layer or migrations, allowing deliberate choices.

**Alternative approaches.**

| Approach | Fit and trade-off |
| --- | --- |
| FastAPI (selected) | Typed API contracts, dependency injection and OpenAPI with an explicitly selected persistence stack |
| Django | Integrated ORM, migrations, administration and broader framework conventions; attractive if those integrated features drive the application |
| Flask | Minimal API foundation; additional components and conventions would be needed for typed contracts and dependency composition |
| Single large route/module | Lower initial abstraction overhead, but mixes validation, transport, orchestration and integrations as the platform grows |

FastAPI was selected for the API-oriented design, not because a performance
benchmark established superiority over Django or Flask. Async endpoints and
database sessions support I/O concurrency when the underlying operations
are non-blocking; they do not make every provider or network call faster.

**Trade-off.** Mapping and abstraction introduce files and indirection. Some application modules still import concrete infrastructure. This is modular, Clean Architecture-inspired organization rather than perfect framework-independent architecture.

**Evidence:** [Architecture](ARCHITECTURE.md), [API dependencies](../app/api/dependencies/).

### ADR-002 · PostgreSQL, SQLAlchemy async and Alembic

**Context.** Identity and reviews require related durable records, constraints and controlled state transitions. Candidate execution needs safe concurrent updates and persistence when remote operations fail.

**Decision.** PostgreSQL stores platform-owned state. SQLAlchemy provides ORM/data access, async engine/session lifecycle, queries and connection pooling. Alembic records and applies versioned schema migrations.

```mermaid
flowchart LR
    API["Application operation"] --> Repo["SQLAlchemy repositories"]
    Repo --> Session["AsyncSession"]
    Session --> Pool["Engine connection pool"]
    Pool --> DB[("PostgreSQL")]
    Scripts["Alembic migrations"] --> Schema["Versioned schema"]
    Schema --> DB
    classDef ops fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    classDef schema fill:#E0E7FF,stroke:#4F46E5,color:#1E1B4B,stroke-width:2px
    classDef storage fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    class API,Repo,Session,Pool ops
    class Scripts,Schema schema
    class DB storage
```

The three technologies have separate responsibilities:

| Component | Responsibility |
| --- | --- |
| PostgreSQL | Relational data, constraints, transactions and concurrency control |
| SQLAlchemy async | Models, queries, repositories, sessions and transaction boundaries |
| Engine connection pool | Checks out and returns reusable database connections; limits depend on configured pool settings |
| Alembic | Ordered, reviewable migration scripts and database revision tracking |

A session represents a unit of work; it is not a permanently dedicated physical
connection. The engine can reuse connections across sessions as they are
returned to the pool. Async database access does not remove the need for
short transactions, correct rollback behavior and suitable pool limits.

**Alternative approaches.**

| Alternative | Reason the selected stack fits |
| --- | --- |
| SQLite | Convenient for simple local applications; PostgreSQL fits the platform's relational concurrency and coordination requirements |
| Document-oriented database | Flexible documents are useful, but the platform's related identities, approvals and candidate state naturally fit relational constraints |
| Direct SQL everywhere | Provides fine-grained control; SQLAlchemy centralizes repeatable data mapping and session management while still allowing explicit queries |
| Framework-managed ORM and migrations | Django integrates these functions; FastAPI does not impose an ORM or migration tool, so SQLAlchemy and Alembic provide explicit equivalents |

Alembic is not a replacement for SQLAlchemy. It changes the database schema
through versioned revisions; SQLAlchemy models and sessions operate on that
schema during application execution. Mixing up the two can lead to models
and deployed database structures drifting apart.

**Trade-off.** Schema evolution, pool configuration and async sessions need operational discipline. No benchmark comparing database products is claimed.

**Evidence:** [engine.py](../app/infrastructure/database/engine.py), [session.py](../app/infrastructure/database/session.py), [Alembic revisions](../alembic/versions/).

### ADR-003 · ServiceNow remains the ITSM system of record

**Context.** An external AI backend can assist ITSM operations, but duplicating incidents, SLA state, group ownership and Problem lifecycle creates consistency problems.

**Decision.** Use ServiceNow REST and scoped integration resources for native operations. Keep platform identity, approvals and execution checkpoints in PostgreSQL.

**Benefit.** Human agents use the native Workspace and activity history. Existing ServiceNow priority/SLA/notification and Problem permissions remain authoritative for the PDI.

**Alternative.** Maintain a second incident/Problem database and synchronize it
with ServiceNow. This would introduce duplicated operational state and more
conflict/reconciliation paths. Local storage is instead limited to
platform-owned data and the checkpoints needed to coordinate integrations.

**Trade-off.** Backend behavior depends on ServiceNow ACLs, native rules, available choice fields, custom fields and deployed scripted resources. Cross-instance configuration requires verification.

### ADR-007 · Persist creation claim before remote POST

**Context.** A distributed write can succeed remotely while the client times out. A local DB commit and a ServiceNow REST operation cannot be assumed atomic.

**Decision.** Commit the execution claim before issuing one controlled create. Use a persistent correlation key and verify native response/read-back identity and payload. Reconcile uncertain outcomes; never recreate based merely on a missing response.

```mermaid
flowchart TD
    Claim["Durable CREATING claim"] --> POST["Send native Problem POST"]
    POST --> Response{"Verified response / read-back?"}
    Response -->|Yes| Success["Store native reference"]
    Response -->|No| Uncertain["Persist uncertain creation state"]
    Uncertain --> Lookup["Lookup exact correlation"]
    Lookup --> Verified{"One verified matching Problem?"}
    Verified -->|Yes| Success
    Verified -->|No| Hold["Remain unresolved for review"]
    Success --> Resume["Continue linking"]
    classDef initial fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    classDef caution fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef pass fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    class Claim,POST,Lookup initial
    class Response,Verified,Uncertain,Hold caution
    class Success,Resume pass
```

**Alternative rejected.** Blindly retrying a timed-out POST risks creating a second Problem. An external correlation field is not itself a guaranteed remote unique index.

**Trade-off.** Some uncertain cases need manual resolution, and committed claims require durable recovery logic. This design reduces duplicate risk; it does not establish general exactly-once execution across independent systems.

**Evidence:** [execution service](../app/application/problem/execution_service.py), [Problem write adapter](../app/infrastructure/servicenow/problem_write_service.py), [candidate repository](../app/infrastructure/database/repositories/problem_candidate.py).

### ADR-008 · Checkpointed incident association

**Context.** Creation can succeed while linking the third or fourth supporting incident fails. Repeating the entire workflow would be unsafe.

**Decision.** Retain the verified Problem reference, inspect each supporting incident's current association, persist verified linking progress, report partial failure, and resume supported work on an authorized retry. Never overwrite a conflicting Problem association merely to make a count match.

A retry is a continuation from durable state, not a request to recreate the
Problem. Each previously verified link is still subject to the applicable
current-evidence and conflict checks.

```mermaid
flowchart LR
    Ref["Verified Problem reference"] --> Check{"Inspect incident association"}
    Check -->|"Already linked here"| Persist["Record verified checkpoint"]
    Check -->|"Eligible and unlinked"| Link["Link and verify"]
    Link --> Persist
    Check -->|"Different Problem / invalid evidence"| Hold["Stop and report conflict"]
    Link -->|"Uncertain or failed"| Hold
    Persist --> Next["Continue remaining work"]
    classDef ops fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    classDef caution fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef safe fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    classDef block fill:#FEE2E2,stroke:#DC2626,color:#7F1D1D,stroke-width:2px
    class Ref,Link ops
    class Check caution
    class Persist,Next safe
    class Hold block
```

**Trade-off.** Additional state and revalidation complicate the executor. Progress is recoverable, not a single all-or-nothing remote transaction.

**Evidence:** [incident link service](../app/infrastructure/servicenow/incident_link_service.py), [link-checkpoint migration](../alembic/versions/5ad72112d5e6_add_incident_link_checkpoints.py).

### ADR-012 · Transactional test isolation

**Context.** Repository tests may call commit and contaminate subsequent tests.

**Decision.** Use a fixture-owned outer connection transaction with a savepoint-joining test session; roll back the outer transaction in teardown.

A test may call a repository commit without escaping the fixture's outer
transaction because the test session joins through a savepoint
(`join_transaction_mode="create_savepoint"`). The fixture rolls back the outer
transaction at teardown.

**Alternative.** Recreate or truncate database tables between tests. That
approach can provide isolation when configured carefully, but it adds setup
and cleanup work and risks destructive operations against a misconfigured
database.

**Trade-off.** Isolation only covers participating operations. A dedicated database is still essential, and independent remote side effects are not rolled back.

**Evidence:** [conftest.py](../tests/conftest.py), [Testing](TESTING.md).

## AI governance and evaluation

### ADR-004 · Multiple AI providers and deterministic fallback

**Context.** A model may be unavailable due to network issues, quota, invalid output or local model availability.

**Decision.** Use provider contracts and orchestrators with structured response validation, multiple inference options and deterministic fallback for incident classification and the separate RCA pipeline.

| Pipeline | Implemented approach |
| --- | --- |
| Incident classification | Configured AI provider; documented Gemini → Ollama → deterministic rule fallback when Gemini is preferred |
| Semantic embeddings | Configured local embedding provider; optional Gemini fallback |
| RCA | Separate orchestrator; optional Gemini RCA, available Ollama RCA and deterministic rule fallback |
| Optional causal detection | Gemini selected in the current dependency; Ollama causal fallback explicitly disabled |

Deterministic rules provide a bounded alternative when model prediction cannot
be used. They do not reproduce the reasoning capabilities of a language model,
and the fallback behavior of one pipeline must not be inferred for another.

**Alternative.** A single provider is simpler but couples availability and output handling to one external dependency.

**Trade-off.** Output quality, latency and capabilities vary. Structured validation catches malformed values, not every semantic error. Each pipeline has independent fallback behavior; the experimental causal branch does not enable local causal fallback in the current dependency.

### ADR-005 · Compare evidence rather than only symptoms

**Context.** Five recurring tickets can have different categories or descriptions but share a technical mechanism. Equally, identical symptoms can originate from unrelated causes.

**Decision.** Standard detection uses hybrid lexical/semantic and contextual evidence when enabled, with deterministic degradation. Add optional causal evidence extraction and grouping and compare existing Problems before execution. Test multi-view similarity separately.

| Approach | Strength | Limitation / status |
| --- | --- | --- |
| Exact normalized text | Deterministic and easy to explain | Misses differently worded incidents |
| Hybrid lexical and semantic analysis | Combines wording with semantic/contextual signals | Standard path depends on usable embeddings and configured similarity rules |
| Causal evidence extraction and grouping | Can identify a common documented mechanism across different symptoms | Optional path; depends on evidence quality and provider availability |
| Multi-view similarity | Explores additional representations and weighted similarity | Experimental; not the default runtime path |

**Evaluation boundary.** The recorded multi-view calibration evaluated 936
training configurations per embedding provider, with none accepted for
either provider. The updated causal evaluation recovered all expected pairs
and groups in a 24-incident synthetic holdout, while bounded-recovery
training recall remained 76.19% against an 80% target. The sparse causal
evaluation was incomplete because of provider rate limiting. These results
justify further evaluation, not a claim of general model accuracy.
See [AI Evaluation](AI_EVALUATION.md) for the metrics and limitations.

**Trade-off.** Conservative clustering can miss true patterns. Aggressive similarity can merge unrelated faults. Sparse evidence, incorrect close notes and provider variability make human review essential. The multi-view calibration failed overall acceptance; it remains experimental.

### ADR-006 · Human review of an immutable snapshot

**Context.** An AI-generated suggestion should not directly create a native Problem, particularly when root-cause or duplicate evidence is ambiguous.

**Decision.** Validate a creation snapshot, preserve exact evidence/digest, require authorized independent review and bind approval to that snapshot. Revalidate current evidence before creation. Residual duplicate review is explicitly acknowledged only after examination.

```mermaid
flowchart LR
    Evidence["Documented incidents"] --> Proposal["AI / deterministic proposal"]
    Proposal --> Guard["Validate cause + duplicate evidence"]
    Guard --> Snap["Immutable snapshot + digest"]
    Snap --> Person["Independent human reviewer"]
    Person -->|"Approved exact digest"| Recheck["Current evidence verification"]
    Recheck --> Execute["Controlled ServiceNow write"]
    Person -->|"Reject"| Stop["No native creation"]
    classDef ai fill:#E0E7FF,stroke:#4F46E5,color:#1E1B4B,stroke-width:2px
    classDef review fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef safe fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    classDef block fill:#FEE2E2,stroke:#DC2626,color:#7F1D1D,stroke-width:2px
    class Evidence,Proposal,Guard,Snap ai
    class Person,Recheck review
    class Execute safe
    class Stop block
```

The preview is distinct from submission; approval is distinct from execution.
Approval authorizes the reviewed candidate snapshot, not unrestricted future
writes. Duplicate-review acknowledgement does not prove that no duplicate
exists, so current evidence and dependencies still matter at execution time.

A digest detects a mismatch between reviewed and executed snapshot content. It is not a digital signature, an authorization token or a proof of truth. The authorization and repository state checks remain essential.

**Alternative.** Direct LLM-to-ServiceNow creation would shorten the workflow
but remove the explicit approval boundary and make evidence changes harder
to distinguish from the originally approved proposal.

**Trade-off.** Candidate review adds operational latency, but prevents silent expansion of AI authority.

**Evidence:** [candidate approval service](../app/application/problem/candidate_approval_service.py), [snapshot codec](../app/application/problem/snapshot_codec.py), [creation contract](../app/application/problem/creation_contract.py), [duplicate review](../app/application/problem/duplicate_review.py).

### ADR-009 · Cause-based routing and conservative auto-assignment

**Context.** A majority of supporting incidents might have been assigned to application support even though the documented common mechanism is DNS-related.

**Decision.** Classify the accepted root cause, resolve the group against ServiceNow, assign an individual only if the group has exactly one eligible active member, preserve existing operational ownership, and derive initial severity from the strongest eligible supporting incident.

**Alternative.** Choose the most common previous assignment group or randomly
select a member. Neither demonstrates that the selected team owns the
documented failure mechanism or that the agent is eligible. Initial severity
is derived from supporting evidence, not an unrestricted AI priority guess.

**Trade-off.** Multi-member groups require manual/workload-aware assignment policy. Read-before-write and read-back verification reduce update risk but cannot fully eliminate race conditions.

**Evidence:** [routing service](../app/application/problem/routing_service.py), [assignment service](../app/infrastructure/servicenow/assignment_service.py).

## Security and operational boundaries

### ADR-010 · Explicit instance authorization and separate roles

**Context.** General login approval is not equivalent to privileged Problem Management authorization.

**Decision.** Require a matching explicitly authorized HTTPS instance plus verified, mapped, active and approved account, operation-specific allowlists and no self-review. Protect callbacks separately from ordinary bearer-token operations.

```mermaid
flowchart TD
    Token["Authenticated platform identity"] --> User{"Active, verified,<br/>mapped and approved?"}
    User -->|No| Deny["Deny"]
    User -->|Yes| Instance{"Authorized instance matches?"}
    Instance -->|No| Deny
    Instance -->|Yes| Role{"Required role?"}
    Role -->|No| Deny
    Role -->|Yes| Separate{"Review action is<br/>not self-review?"}
    Separate -->|No| Deny
    Separate -->|Yes| Context["Additional operation<br/>and candidate-state checks"]
    classDef control fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    classDef caution fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef deny fill:#FEE2E2,stroke:#DC2626,color:#7F1D1D,stroke-width:2px
    class Token,Context control
    class User,Instance,Role,Separate caution
    class Deny deny
```

The diagram illustrates logical authorization and candidate-state gates, not
the exact order of checks for every API. Backend allowlists and platform
identity checks do not grant native ServiceNow roles. The configured
integration identity and native agent permissions must also be appropriate
for their respective operations.

| Boundary | Control |
| --- | --- |
| Platform authentication | Verified identity and ordinary access-token checks |
| Enterprise service access | Active, approved and mapped account |
| Privileged Problem operations | Matching explicitly authorized instance plus operation-specific user-ID allowlists |
| Candidate review | Independent reviewer; no self-review |
| ServiceNow callbacks | Separate webhook authentication |
| Native ITSM operations | ServiceNow ACLs, roles and instance configuration |

**Alternative.** A complete database-backed permission system could offer more
flexible administration, but requires a larger permission model and lifecycle.
General login approval alone would be an insufficient privilege boundary.

**Trade-off.** Configuration-based UUID allowlists are straightforward for this milestone but require administration and restart/configuration management. They are not a full dynamic RBAC or multi-tenant authorization platform.

Secrets must remain in local configuration or an appropriate secret store, never Git. If a key or credential has been exposed, revoke/rotate it and investigate access; deleting the current file alone does not invalidate prior credentials. Production hardening should include least-privilege integration accounts, reviewed ACLs and protected callback transport.

**Evidence:** [Problem access policy](../app/application/problem/access_policy.py), [Problem dependencies](../app/api/dependencies/problem.py), [configuration template](../.env.example).

**Authentication boundary.** The OAuth2 password-form token endpoint and
`OAuth2PasswordBearer` define the platform Bearer-token interface; signed JWTs
carry access and refresh credentials. This does not equate login with
enterprise access, imply federated SSO or change the ServiceNow integration
authentication method.

### ADR-011 · Native ServiceNow notifications instead of duplicating operational alerts

**Context.** ServiceNow already manages task assignment and SLA lifecycle events.

**Decision.** Reuse native notification configuration for assignment and SLA warning/breach behavior. Use the backend's email and event integration for platform transactional workflows.

**Trade-off.** Notification coverage depends on instance configuration, roles and recipient settings. There is no separate multi-channel notification engine in this project milestone.

The manual approval decision email feature added on 24 December 2026 reuses
the existing Resend provider and HTML renderer. Approval/rejection state is
committed before constructing the email provider and attempting delivery.
The approval row lock and pending-state validation protect the existing
decision from repeat processing. Provider errors do not roll back committed
workflow state.

**Residual risk.** A crash or failure after the decision commits but before
a successful send may leave a user without its notification. The milestone
does not implement a persistent notification outbox, exactly-once delivery
or automatic retry. These are optional future reliability improvements.

A second notification subsystem could provide cross-channel fallback, but
would duplicate operational event delivery and require additional tracking
and recovery guarantees. It is not part of this implemented milestone.

### ADR-013 · Persist abuse controls and revocable JWT sessions

**Decision.** Use PostgreSQL for persistent fixed-window request counters, OTP attempt/resend state and current refresh-token IDs. Bind each access or refresh token to a session; serialize refresh and logout with row locks. Commit replay revocation before returning an error. Preserve OAuth2 form login and token response shapes, with a new logout operation.

**Why.** Stateless JWT checking alone cannot revoke an issued session immediately. In-memory counters would reset on restart and differ between workers. Separate rate-limit transactions prevent failed downstream work from resetting attempt counts.

**Trade-off.** Authenticated requests and rate-limited operations now require database access. Clients must replace rotated refresh tokens and prevent concurrent refreshes. A valid replay revokes that family, and existing session-less tokens require a fresh login. Generic login failures reduce account enumeration but registration, username availability and some verification state responses remain distinguishable.

**Evidence:** [Session service](../app/application/auth/session_service.py), [rate-limit service](../app/application/auth/rate_limit.py), [security validation](TESTING.md#security-hardening-validation).

## Known risks and next steps

| Concern | Existing mitigation | Remaining work before production |
| --- | --- | --- |
| AI hallucination or misleading incident text | Structured contracts, evidence quotes, validation, reviewer approval | Broader adversarial/evidence testing and policy-controlled data processing |
| Cloud model data exposure | Configurable cloud analysis features | Data classification, retention/egress policy and redaction |
| External timeouts | Durable creation claim and read-back/reconciliation | Operational recovery playbooks and monitoring |
| Concurrent modifications | Row-level coordination and remote re-read verification | Stronger remote conditional updates/uniqueness where supported |
| Partial association | Persisted checkpoints | Wider failure-injection and live recovery tests |
| Incorrect agent assignment | Group validation, unique active member policy | Workload and eligibility policy for larger groups |
| Database/test contamination | Async transactional fixtures | Dedicated databases in automated environments |
| API performance | Modular HTTP and async SQLAlchemy infrastructure | Measure blocking behavior, throughput and backpressure |
| Credential security | External config, token/password/OTP, persistent session and webhook controls | Rotate/retire any formerly exposed credentials; startup secret-strength checks, production access review and monitoring |
| Dependency security | Pinned requirements and advisory scan | Resolve and re-audit reported advisories; compatibility testing before package updates |
| Experimental detector quality | Labeled calibration and holdout analysis | Independent broader data and repeat acceptance |
| Approval decision email delivery | Post-commit attempt and failure logging | Durable outbox/retry, delivery monitoring, concurrent-callback integration testing |
| Deployment | Local PDI workflow | Production deployment, environment automation and operational observability |

These are future hardening opportunities, not implied existing features. Do not introduce arbitrary microservices, queues or schedulers simply to make the project sound more complex. Measure operational needs before expanding architecture.

## Project walkthrough for interviews

### 60-second explanation

The ServiceNow AI Platform is a modular Python backend that enables authenticated users to create native ITSM incidents from unstructured issues. It uses Gemini, Ollama and deterministic fallback for accessible prediction, validates assignment through ServiceNow and links the platform identity to the native caller. Its Problem Management workflow analyzes resolved historical incidents, produces evidence-based RCA, screens duplicates, requires independent snapshot approval, then safely creates or recovers one native Problem and links supporting incidents. PostgreSQL preserves identity and execution state, while native ServiceNow handles the human operational lifecycle. The architecture deliberately separates AI advice from authorization and verified external writes.

### Technical discussion points

| Question | Key answer |
| --- | --- |
| Why not let an LLM call ServiceNow directly? | Recommendations need validation, authorization, provenance and recoverable write semantics. |
| Why FastAPI rather than Django? | The project is API-oriented and benefits from typed contracts, dependency injection and an explicitly selected database stack. Django's integrated features are valuable for other requirements. |
| Why SQLAlchemy and Alembic? | SQLAlchemy handles model/data access and transactional sessions; Alembic tracks and applies schema revisions. FastAPI does not supply those layers itself. |
| What is connection pooling? | The engine reuses checked-in database connections rather than opening a new physical connection for each operation. Sessions manage units of work and acquire connections as needed. |
| Why use PostgreSQL? | Relational identity, approval, constraints, transactions and candidate-state coordination. |
| How do you prevent duplicate Problems? | Evidence screening, snapshot registration, execution coordination, stored correlation, verification and reconciliation. |
| What happens if a POST times out? | Preserve uncertain creation state; verify a matching native record and avoid blind retry. |
| How does the AI determine responsibility? | Classify documented cause, then validate actual native group and eligible member. |
| Why keep human approval? | Root-cause recommendations and residual duplicate comparisons can be wrong; create only after reviewing exact evidence. |
| Why not claim 100% accuracy? | One live case and synthetic holdout result are not representative of production. Other calibration runs failed acceptance. |
| How do tests avoid dirty state? | Fixture-owned outer transactions and savepoint sessions, dedicated test database and mocked external services. |
| What would you improve next? | Independent AI evaluation, measured reliability and security hardening, not adding features solely for complexity. |

### Verified project outcome

The demonstrated native Problem PRB0040003 linked all five supporting incidents, routed to Network Support based on stale DNS cause, preserved the same Problem and assignment on repeated execution, and completed the native human-managed PDI workflow. The recorded December 25, 2026 regression suite passed 1,619 tests and
147 subtests, including 35 Problem routing tests and 12 approval decision email tests within the main suite;
the security migration was verified at revision `c84a21e9b6d7` (head). Both manual decision emails were delivered during the 24 December PDI demonstration. Closure was explicitly simulated; it did not establish a real infrastructure fix.

## Documentation complete

For exact installation steps, API contracts, test procedures and recorded AI
results, consult the earlier chapters rather than inferring additional
implementation guarantees from these design decisions.

<p align="center">
  <a href="../README.md#documentation-navigator"><img src="https://img.shields.io/badge/Return%20to%20documentation%20navigator-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxyZWN0IHg9IjQiIHk9IjQiIHdpZHRoPSIxNiIgaGVpZ2h0PSIxNiIgcng9IjIiLz48cGF0aCBkPSJNOCA5aDggTTggMTNoOCBNOCAxN2g1Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="28" alt="Return to documentation navigator"></a>
</p>

---

<p align="center">
  <a href="TESTING.md"><img src="https://img.shields.io/badge/Previous%3A%20Testing-475569?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik0yMCAxMkg1IE0xMSA2bC02IDYgNiA2Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="28" alt="Previous: Testing"></a>
  &nbsp;
  <a href="../README.md"><img src="https://img.shields.io/badge/Home-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Im0zIDEwIDktNyA5IDcgTTUgOXYxMmgxNFY5IE0xMCAyMXYtN2g0djciLz48L3N2Zz4%3D&amp;logoColor=white" height="28" alt="Home"></a>
</p>

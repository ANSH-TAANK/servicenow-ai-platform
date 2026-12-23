# 07 · Engineering Design Decisions

[![Previous](https://img.shields.io/badge/Previous-Testing-475569?style=for-the-badge)](TESTING.md)
[![Home](https://img.shields.io/badge/README-475569?style=for-the-badge&logo=github)](../README.md)

> Architecture decision record (ADR) collection: why the platform is structured this way, what alternatives were considered, and which trade-offs remain. These are retrospective explanations of the implemented design, not claims that every alternative was formally benchmarked.

## Contents

- [Decision summary](#decision-summary)
- [Reliability and data consistency](#reliability-and-data-consistency)
- [AI governance and evaluation](#ai-governance-and-evaluation)
- [Security and operational boundaries](#security-and-operational-boundaries)
- [Known risks and next steps](#known-risks-and-next-steps)
- [Project walkthrough for interviews](#project-walkthrough-for-interviews)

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
| 011 | Native notifications and event delivery | Reuse operational ServiceNow capabilities | Depends on configured channels and events |
| 012 | Transactional test isolation | Repeatable repository tests | Fixture boundaries, dedicated database required |

## Reliability and data consistency

### ADR-001 · Modular FastAPI and Clean Architecture-inspired layers

**Context.** The backend grew from incident creation to auth, approvals, identity, notifications and governed Problem execution. Putting all transport, business logic and external calls in route handlers would make extension and isolated testing harder.

**Decision.** Keep versioned HTTP endpoints/dependencies, application use cases, domain contracts, infrastructure adapters and core security/configuration distinct. Use injectable providers and repositories where suitable.

**Rationale.** FastAPI offers typed request/response models, validation, dependency injection and generated OpenAPI. The framework does not prescribe a database layer or migrations, allowing deliberate choices.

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
    classDef ops fill:#DBEAFE,stroke:#2563EB,color:#172554
    classDef schema fill:#E0E7FF,stroke:#4F46E5,color:#1E1B4B
    classDef storage fill:#DCFCE7,stroke:#16A34A,color:#14532D
    class API,Repo,Session,Pool ops
    class Scripts,Schema schema
    class DB storage
```

Connection pooling reuses database connections rather than establishing one physical connection per query. A session manages unit-of-work and transaction semantics. Alembic is not the ORM; it controls schema evolution.

**Alternatives.** SQLite for simpler local development, direct SQL, document databases, or an integrated framework ORM were possible. The chosen stack aligns with relational identity and approval data, transaction/locking needs and FastAPI's explicit architecture.

**Trade-off.** Schema evolution, pool configuration and async sessions need operational discipline. No benchmark comparing database products is claimed.

**Evidence:** [engine.py](../app/infrastructure/database/engine.py), [session.py](../app/infrastructure/database/session.py), [Alembic revisions](../alembic/versions/).

### ADR-003 · ServiceNow remains the ITSM system of record

**Context.** An external AI backend can assist ITSM operations, but duplicating incidents, SLA state, group ownership and Problem lifecycle creates consistency problems.

**Decision.** Use ServiceNow REST and scoped integration resources for native operations. Keep platform identity, approvals and execution checkpoints in PostgreSQL.

**Benefit.** Human agents use the native Workspace and activity history. Existing ServiceNow priority/SLA/notification and Problem permissions remain authoritative for the PDI.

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
    classDef initial fill:#DBEAFE,stroke:#2563EB,color:#172554
    classDef caution fill:#FEF3C7,stroke:#D97706,color:#78350F
    classDef pass fill:#DCFCE7,stroke:#16A34A,color:#14532D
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

**Trade-off.** Additional state and revalidation complicate the executor. Progress is recoverable, not a single all-or-nothing remote transaction.

**Evidence:** [incident link service](../app/infrastructure/servicenow/incident_link_service.py), [link-checkpoint migration](../alembic/versions/5ad72112d5e6_add_incident_link_checkpoints.py).

### ADR-012 · Transactional test isolation

**Context.** Repository tests may call commit and contaminate subsequent tests.

**Decision.** Use a fixture-owned outer connection transaction with a savepoint-joining test session; roll back the outer transaction in teardown.

**Trade-off.** Isolation only covers participating operations. A dedicated database is still essential, and independent remote side effects are not rolled back.

**Evidence:** [conftest.py](../tests/conftest.py), [Testing](TESTING.md).

## AI governance and evaluation

### ADR-004 · Multiple AI providers and deterministic fallback

**Context.** A model may be unavailable due to network issues, quota, invalid output or local model availability.

**Decision.** Use provider contracts and orchestrators with structured response validation, multiple inference options and deterministic fallback for incident classification and the separate RCA pipeline.

**Alternative.** A single provider is simpler but couples availability and output handling to one external dependency.

**Trade-off.** Output quality, latency and capabilities vary. Structured validation catches malformed values, not every semantic error. Each pipeline has independent fallback behavior; the experimental causal branch does not enable local causal fallback in the current dependency.

### ADR-005 · Compare evidence rather than only symptoms

**Context.** Five recurring tickets can have different categories or descriptions but share a technical mechanism. Equally, identical symptoms can originate from unrelated causes.

**Decision.** Standard detection uses hybrid lexical/semantic and contextual evidence when enabled, with deterministic degradation. Add optional causal evidence extraction and grouping and compare existing Problems before execution. Test multi-view similarity separately.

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
    classDef ai fill:#E0E7FF,stroke:#4F46E5,color:#1E1B4B
    classDef review fill:#FEF3C7,stroke:#D97706,color:#78350F
    classDef safe fill:#DCFCE7,stroke:#16A34A,color:#14532D
    classDef block fill:#FEE2E2,stroke:#DC2626,color:#7F1D1D
    class Evidence,Proposal,Guard,Snap ai
    class Person,Recheck review
    class Execute safe
    class Stop block
```

A digest detects a mismatch between reviewed and executed snapshot content. It is not a digital signature, an authorization token or a proof of truth. The authorization and repository state checks remain essential.

**Trade-off.** Candidate review adds operational latency, but prevents silent expansion of AI authority.

### ADR-009 · Cause-based routing and conservative auto-assignment

**Context.** A majority of supporting incidents might have been assigned to application support even though the documented common mechanism is DNS-related.

**Decision.** Classify the accepted root cause, resolve the group against ServiceNow, assign an individual only if the group has exactly one eligible active member, preserve existing operational ownership, and derive initial severity from the strongest eligible supporting incident.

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
    classDef control fill:#DBEAFE,stroke:#2563EB,color:#172554
    classDef caution fill:#FEF3C7,stroke:#D97706,color:#78350F
    classDef deny fill:#FEE2E2,stroke:#DC2626,color:#7F1D1D
    class Token,Context control
    class User,Instance,Role,Separate caution
    class Deny deny
```

The diagram illustrates the logical policy for review/execution, not the exact order of checks for every API.

**Trade-off.** Configuration-based UUID allowlists are straightforward for this milestone but require administration and restart/configuration management. They are not a full dynamic RBAC or multi-tenant authorization platform.

Secrets must remain in local configuration or an appropriate secret store, never Git. If a key or credential has been exposed, revoke/rotate it and investigate access; deleting the current file alone does not invalidate prior credentials. Production hardening should include least-privilege integration accounts, reviewed ACLs and protected callback transport.

### ADR-011 · Native ServiceNow notifications instead of duplicating operational alerts

**Context.** ServiceNow already manages task assignment and SLA lifecycle events.

**Decision.** Reuse native notification configuration for assignment and SLA warning/breach behavior. Use the backend's email and event integration for platform transactional workflows.

**Trade-off.** Notification coverage depends on instance configuration, roles and recipient settings. There is no separate multi-channel notification engine in this project milestone.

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
| Credential security | External config, token/password/OTP and webhook controls | Production secret lifecycle, access review, monitoring and callback hardening |
| Experimental detector quality | Labeled calibration and holdout analysis | Independent broader data and repeat acceptance |
| Deployment | Local PDI workflow | Production deployment, environment automation and operational observability |

These are future hardening opportunities, not implied existing features. Do not introduce arbitrary microservices, queues or schedulers simply to make the project sound more complex. Measure operational needs before expanding architecture.

## Project walkthrough for interviews

### 60-second explanation

The ServiceNow AI Platform is a modular Python backend that enables authenticated users to create native ITSM incidents from unstructured issues. It uses Gemini, Ollama and deterministic fallback for accessible prediction, validates assignment through ServiceNow and links the platform identity to the native caller. Its Problem Management workflow analyzes resolved historical incidents, produces evidence-based RCA, screens duplicates, requires independent snapshot approval, then safely creates or recovers one native Problem and links supporting incidents. PostgreSQL preserves identity and execution state, while native ServiceNow handles the human operational lifecycle.

### Technical discussion points

| Question | Key answer |
| --- | --- |
| Why not let an LLM call ServiceNow directly? | Recommendations need validation, authorization, provenance and recoverable write semantics. |
| Why SQLAlchemy and Alembic? | Data access/session management and explicit schema migration solve different problems. |
| Why use PostgreSQL? | Relational identity, approval, constraints, transactions and candidate-state coordination. |
| How do you prevent duplicate Problems? | Evidence screening, snapshot registration, execution coordination, stored correlation, verification and reconciliation. |
| What happens if a POST times out? | Preserve uncertain creation state; verify a matching native record and avoid blind retry. |
| How does the AI determine responsibility? | Classify documented cause, then validate actual native group and eligible member. |
| Why keep human approval? | Root-cause recommendations and residual duplicate comparisons can be wrong; create only after reviewing exact evidence. |
| Why not claim 100% accuracy? | One live case and synthetic holdout result are not representative of production. Other calibration runs failed acceptance. |
| How do tests avoid dirty state? | Fixture-owned outer transactions and savepoint sessions, dedicated test database and mocked external services. |
| What would you improve next? | Independent AI evaluation, measured reliability and security hardening, not adding features solely for complexity. |

### Verified project outcome

The demonstrated native Problem PRB0040003 linked all five supporting incidents, routed to Network Support based on stale DNS cause, preserved the same Problem and assignment on repeated execution, and completed the native human-managed PDI workflow. The final recorded regression suite passed 1,559 tests and 117 subtests. Closure was explicitly simulated; it did not establish a real infrastructure fix.

---

[![Previous](https://img.shields.io/badge/Previous-Testing-475569?style=for-the-badge)](TESTING.md)
[![Home](https://img.shields.io/badge/Return_to-README-2563EB?style=for-the-badge&logo=github)](../README.md)

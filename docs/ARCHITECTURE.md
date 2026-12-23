# 02 · Architecture

[![Previous](https://img.shields.io/badge/Previous-Setup_Guide-475569?style=for-the-badge)](SETUP_GUIDE.md)
[![Home](https://img.shields.io/badge/README-475569?style=for-the-badge&logo=github)](../README.md)
[![Next](https://img.shields.io/badge/Next-Workflows-2563EB?style=for-the-badge)](WORKFLOWS.md)

> A modular, Clean Architecture-inspired FastAPI backend that coordinates AI predictions, identity and ITSM operations while retaining PostgreSQL durability and ServiceNow's native operational lifecycle.

## Contents

- [System context](#system-context)
- [Application layers](#application-layers)
- [Request composition](#request-composition)
- [Persistence architecture](#persistence-architecture)
- [AI architecture](#ai-architecture)
- [ServiceNow integration](#servicenow-integration)
- [Problem Management subsystem](#problem-management-subsystem)
- [Security and reliability](#security-and-reliability)
- [Code map](#code-map)

## System context

```mermaid
flowchart LR
    User["Platform user / reviewer"] -->|"HTTPS / REST"| API
    Agent["ITSM agent"] --> SNow

    subgraph Platform["Python platform"]
        API["FastAPI<br/>API boundary"]
        App["Application services<br/>use cases"]
        Core["Domain rules<br/>configuration / security"]
        Adapter["Infrastructure adapters"]
        API --> App
        App --> Core
        App --> Adapter
    end

    Adapter --> DB[("PostgreSQL<br/>durable platform state")]
    Adapter --> AI["Gemini / Ollama<br/>AI inference"]
    Adapter --> Email["Resend"]
    Adapter -->|"Table + scripted REST"| SNow["ServiceNow<br/>authoritative ITSM records"]
    SNow -. "Authenticated callbacks" .-> API
    SNow --- UI["Companion scoped app<br/>approval dashboards"]
    classDef entry fill:#DBEAFE,stroke:#2563EB,color:#172554
    classDef core fill:#E0E7FF,stroke:#4F46E5,color:#1E1B4B
    classDef store fill:#DCFCE7,stroke:#16A34A,color:#14532D
    classDef external fill:#F3E8FF,stroke:#9333EA,color:#3B0764
    class User,Agent,API entry
    class App,Core,Adapter core
    class DB,SNow store
    class AI,Email,UI external
```

The Python repository is a single modular backend, not a distributed microservice deployment. The companion ServiceNow SDK application is separate from it. It owns the approval/dashboard experience within ServiceNow; Swagger and HTTP clients are the entry points for this backend's APIs.

### System-of-record boundaries

| Data | Authoritative location | Why |
| --- | --- | --- |
| Platform login and email verification | PostgreSQL | Durable local application identity |
| Enterprise approval/mapping state | Platform database + ServiceNow integration | Platform authorization depends on verified identity and approval |
| Actual incident and Problem records | ServiceNow | Existing native ITSM lifecycle and audit |
| Approval candidate snapshot and execution checkpoints | PostgreSQL | Reproducible review and recovery |
| AI generation/embedding responses | Provider response consumed by application | Recommendations need validation, not direct authority |
| Operational dashboards | Companion ServiceNow application using instance records | Displays actual approval/provisioning activity |

## Application layers

```mermaid
flowchart TD
    P["Presentation<br/>app/api + schemas"] --> A["Application<br/>app/application"]
    A --> D["Domain<br/>app/domain"]
    A --> I["Infrastructure<br/>app/infrastructure"]
    P --> C["Core / security<br/>app/core"]
    A --> C
    I --> C
    I --> APort["Provider and repository contracts<br/>where defined"]
    classDef api fill:#DBEAFE,stroke:#2563EB,color:#172554
    classDef app fill:#E0E7FF,stroke:#4F46E5,color:#1E1B4B
    classDef domain fill:#DCFCE7,stroke:#16A34A,color:#14532D
    classDef infra fill:#F3E8FF,stroke:#9333EA,color:#3B0764
    class P api
    class A,C app
    class D,APort domain
    class I infra
```

Arrows represent major collaboration/dependency directions, not an exhaustive import graph. The implementation uses practical dependency injection and some application-to-concrete-infrastructure imports. It is not a claim of strict dependency inversion for every module.

| Layer | Responsibility | Examples |
| --- | --- | --- |
| API | HTTP schemas, request validation, dependency wiring, authorization and response conversion | [endpoints](../app/api/v1/endpoints/), [dependencies](../app/api/dependencies/) |
| Application | Coordinate workflows, apply policy and invoke providers/repositories | [incident service](../app/application/incident/service.py), [Problem execution](../app/application/problem/execution_service.py) |
| Domain | Entities, enums, validation, domain rules | [incident domain](../app/domain/incident/), [Problem domain](../app/domain/problem/) |
| Infrastructure | External HTTP, AI providers, persistence, email and templates | [infrastructure](../app/infrastructure/) |
| Core | Settings, constants, lifecycle, logging and security helpers | [core](../app/core/) |
| Shared schemas/errors | Shared request/response and domain-independent errors | [schemas](../app/schemas/), [exceptions](../app/exceptions/) |

## Request composition

```mermaid
sequenceDiagram
    autonumber
    actor C as API client
    participant R as FastAPI route
    participant D as Dependencies
    participant S as Application service
    participant P as Provider or repository
    participant X as External system
    C->>R: JSON + bearer token
    R->>D: Validate identity and construct service
    alt Unauthorized
        D-->>C: Reject operation
    else Authorized
        D-->>R: Inject authorized context and service
        R->>S: Typed application request
        S->>P: Business operation
        P->>X: Database / REST / AI call
        X-->>P: Response
        P-->>S: Validated result
        S-->>R: Application result
        R-->>C: Typed response or mapped error
    end
```

Routes should stay thin: the application service coordinates workflow and the infrastructure layer owns transport-specific handling. [main.py](../app/main.py), [API router](../app/api/router.py), [v1 router](../app/api/v1/router.py) and [lifespan.py](../app/core/lifespan.py) are starting points.

The project uses synchronous external HTTP/model calls in parts of its implementation and asynchronous SQLAlchemy sessions. Async endpoints do not make every nested blocking operation non-blocking; this is a relevant scalability boundary for future hardening.

## Persistence architecture

### PostgreSQL entities

```mermaid
flowchart TD
    U[("User")]
    V[("Verification code")]
    A[("User approval")]
    C[("ServiceNow connection")]
    I[("Incident model")]
    E[("Incident resolution event")]
    P[("Problem candidate")]
    X["ServiceNow<br/>external references"]
    U --- V
    U --- A
    U --- C
    U --- P
    I --- E
    U -. identity mapping .-> X
    P -. native Problem reference .-> X
    E -. event correlation .-> X
    classDef storage fill:#DCFCE7,stroke:#16A34A,color:#14532D
    classDef external fill:#F3E8FF,stroke:#9333EA,color:#3B0764
    class U,V,A,C,I,E,P storage
    class X external
```

This is a logical data relationship diagram, not a literal foreign-key ERD. Inspect the ORM definitions and migration scripts for exact columns, constraints and cardinalities. Some model classes support future extensibility; their presence does not imply a complete user-facing workflow.

| Concern | Implementation |
| --- | --- |
| Connection management | [engine.py](../app/infrastructure/database/engine.py), [session.py](../app/infrastructure/database/session.py) |
| Declarative model/shared types | [base.py](../app/infrastructure/database/base.py), [mixins.py](../app/infrastructure/database/mixins.py), [types.py](../app/infrastructure/database/types.py) |
| Models | [models](../app/infrastructure/database/models/) |
| Data access | [repositories](../app/infrastructure/database/repositories/) |
| Schema changes | [Alembic](../alembic/versions/) |

SQLAlchemy provides async ORM/data-access and connection/session management; Alembic manages tracked schema revisions. They solve different problems. Repository methods encapsulate queries and persistence operations instead of embedding SQL directly in endpoints.

### Candidate durability

The [ProblemCandidate model](../app/infrastructure/database/models/problem_candidate.py) and [repository](../app/infrastructure/database/repositories/problem_candidate.py) store:

- Instance identity, submitter, review status, reviewer and review notes.
- Serialized snapshot, digest and evidence fingerprint through the snapshot contract.
- Execution correlation/idempotency key, state, native Problem sys_id and number when verified.
- Incident-link recovery information and error state.

Snapshot identity prevents registering the same serialized candidate repeatedly within its scope. Repository locking and conditional state transitions coordinate approved execution; the external write is not part of a PostgreSQL transaction. Durable recovery records therefore matter as much as the local transaction itself.

## AI architecture

```mermaid
flowchart TD
    Input["Issue or incident evidence"] --> Mode{"Use case"}
    Mode -->|"Incident classification"| Pred["AI orchestrator"]
    Pred --> G["Gemini"]
    G -->|"Failure"| O["Ollama"]
    O -->|"Failure"| R["Deterministic rules"]
    Mode -->|"Historical analysis"| Detect["Detector selector"]
    Detect --> H["Hybrid / deterministic"]
    Detect -. optional experiment .-> C["Gemini causal detector"]
    H --> RCA["RCA orchestrator"]
    C --> RCA
    RCA --> Out["Validated evidence and recommendation"]
    G --> Map["Structured incident prediction"]
    O --> Map
    R --> Map
    Map --> Route["Application validation and routing"]
    Out --> Route
    classDef input fill:#DBEAFE,stroke:#2563EB,color:#172554
    classDef providers fill:#F3E8FF,stroke:#9333EA,color:#3B0764
    classDef output fill:#DCFCE7,stroke:#16A34A,color:#14532D
    class Input,Mode,Pred,Detect input
    class G,O,R,H,C,RCA providers
    class Out,Map,Route output
```

The arrows on the classification chain represent the demonstrated Gemini-first configuration, not universal ordering for every possible configuration.

- [AI orchestrator](../app/application/ai/orchestrator.py) coordinates incident prediction/failover.
- [Provider factory](../app/infrastructure/ai/factory.py) constructs available providers.
- [Embedding factory](../app/infrastructure/ai/embedding_factory.py) constructs embedding providers; [embedding orchestrator](../app/application/problem/embedding_orchestrator.py) handles their application-level use.
- [RCA factory](../app/infrastructure/ai/rca_factory.py) and [RCA orchestrator](../app/application/problem/rca_orchestrator.py) form a separate evidence analysis pipeline.
- [Problem dependencies](../app/api/dependencies/problem.py) select the default resilient detector or optional causal branch.

AI providers do not own ServiceNow task writes. The use case performs the validation and invokes the ServiceNow adapter. See [AI Evaluation](AI_EVALUATION.md) for model-specific limitations.

## ServiceNow integration

| Adapter | Responsibility |
| --- | --- |
| [client.py](../app/infrastructure/servicenow/client.py) | Common HTTP communication and ServiceNow error handling |
| [endpoints.py](../app/infrastructure/servicenow/endpoints.py) | Central endpoint definitions |
| [classification.py](../app/infrastructure/servicenow/classification.py) | ServiceNow-oriented classification handling |
| [assignment_service.py](../app/infrastructure/servicenow/assignment_service.py) | Resolve group and conservative member assignment |
| [user_service.py](../app/infrastructure/servicenow/user_service.py) | ServiceNow identity queries |
| [approval_service.py](../app/infrastructure/servicenow/approval_service.py) | Enterprise approval integration |
| [problem_service.py](../app/infrastructure/servicenow/problem_service.py) | Historical incident and existing Problem queries |
| [problem_write_service.py](../app/infrastructure/servicenow/problem_write_service.py) | Verified Problem creation/recovery |
| [incident_link_service.py](../app/infrastructure/servicenow/incident_link_service.py) | Supporting incident associations |

ServiceNow references may arrive as strings or objects with a `value` field. Normalizing them before comparing or writing identifiers prevents false mismatches. Application services use verified sys_ids for reference fields.

The native priority, SLA and Problem lifecycle behavior remain controlled by the target ServiceNow configuration. The backend does not recreate those mechanisms in a separate task table.

## Problem Management subsystem

```mermaid
flowchart LR
    Hist["Historical incidents"] --> S["Analysis service"]
    S --> Detect["Pattern detection"]
    Detect --> Evidence["RCA / creation contract"]
    Evidence --> Dup["Duplicate screening"]
    Dup --> Snap["Candidate snapshot"]
    Snap --> Review["Human review"]
    Review --> Exec["Execution service"]
    Exec --> SN["ServiceNow Problem"]
    Exec --> Links["Incident links"]
    Links --> Route["Routing service"]
    Snap --> DB[("Candidate repository")]
    Review --> DB
    Exec --> DB
    Links --> DB
    classDef control fill:#DBEAFE,stroke:#2563EB,color:#172554
    classDef evidence fill:#E0E7FF,stroke:#4F46E5,color:#1E1B4B
    classDef persist fill:#DCFCE7,stroke:#16A34A,color:#14532D
    class Hist,S,Review,Exec control
    class Detect,Evidence,Dup,Snap,Route evidence
    class DB,SN,Links persist
```

| Component | Boundary |
| --- | --- |
| [service.py](../app/application/problem/service.py) | Read-only historical analysis and candidate construction |
| [pattern_detector.py](../app/application/problem/pattern_detector.py), [hybrid_pattern_detector.py](../app/application/problem/hybrid_pattern_detector.py), [resilient_pattern_detector.py](../app/application/problem/resilient_pattern_detector.py) | Similarity and graceful fallback |
| [causal_evidence.py](../app/application/problem/causal_evidence.py), [causal_pattern_detector.py](../app/application/problem/causal_pattern_detector.py) | Optional evidence-driven matching |
| [duplicate_detector.py](../app/application/problem/duplicate_detector.py), [duplicate_review.py](../app/application/problem/duplicate_review.py) | Duplicate evidence screening and review |
| [creation_contract.py](../app/application/problem/creation_contract.py), [snapshot_codec.py](../app/application/problem/snapshot_codec.py) | Validated immutable snapshot and serialization |
| [access_policy.py](../app/application/problem/access_policy.py) | Explicit instance and user authorization |
| [candidate_approval_service.py](../app/application/problem/candidate_approval_service.py) | Submission, retrieval and human decision |
| [execution_service.py](../app/application/problem/execution_service.py) | Revalidation, creation, recovery and linking coordination |
| [routing_service.py](../app/application/problem/routing_service.py) | Cause-based routing and verified assignment/severity |

## Security and reliability

| Boundary | Safeguard |
| --- | --- |
| Client → platform | Bearer token, verified identity and approval checks |
| Platform → ServiceNow | Configured integration identity, validated reference values and instance authorization |
| Submitter → reviewer | Separate permissions and prohibition of self-review |
| Reviewer → execution | Exact digest, current evidence, immutable snapshot and legal execution state |
| External communication | Timeout/error handling; ambiguous writes require verification rather than blind retry |
| Database | Transactional repository operations, locked candidate transitions and test savepoints |
| AI → operational action | Schema/evidence validation; human approval for Problem creation |
| Callbacks → platform | Configured webhook authentication |

Password and OTP utilities are in [core/security](../app/core/security/). Logging configuration and error handlers are in [logging.py](../app/core/logging.py) and [handlers.py](../app/exceptions/handlers.py). Do not log tokens, email OTPs or credentials. Incident evidence sent to external models must be authorized.

## Code map

A recommended reading order for understanding implementation:

1. [main.py](../app/main.py) → [lifespan.py](../app/core/lifespan.py) → [settings.py](../app/core/settings.py) → [config.py](../app/core/config.py).
2. [auth endpoint](../app/api/v1/endpoints/auth.py) → [authentication service](../app/application/auth/service.py) → [user repository](../app/infrastructure/database/repositories/user.py).
3. [incident dependencies](../app/api/dependencies/incident.py) → [IncidentService](../app/application/incident/service.py) → [AI orchestrator](../app/application/ai/orchestrator.py) → [ServiceNow assignment](../app/infrastructure/servicenow/assignment_service.py).
4. [Problem endpoint](../app/api/v1/endpoints/problem.py) → [Problem dependencies](../app/api/dependencies/problem.py) → [analysis service](../app/application/problem/service.py).
5. [Creation contract](../app/application/problem/creation_contract.py) → [approval service](../app/application/problem/candidate_approval_service.py) → [repository](../app/infrastructure/database/repositories/problem_candidate.py).
6. [Execution service](../app/application/problem/execution_service.py) → [write adapter](../app/infrastructure/servicenow/problem_write_service.py) → [link adapter](../app/infrastructure/servicenow/incident_link_service.py) → [routing](../app/application/problem/routing_service.py).
7. Read corresponding [tests](../tests/) alongside the implementation to understand negative cases, not only normal requests.

---

[![Previous](https://img.shields.io/badge/Previous-Setup_Guide-475569?style=for-the-badge)](SETUP_GUIDE.md)
[![Home](https://img.shields.io/badge/README-475569?style=for-the-badge&logo=github)](../README.md)
[![Next](https://img.shields.io/badge/Next-Workflows-2563EB?style=for-the-badge)](WORKFLOWS.md)

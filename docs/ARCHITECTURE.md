# 02 · Architecture

<p align="center">
  <a href="SETUP_GUIDE.md"><img src="https://img.shields.io/badge/Previous%3A%20Setup%20Guide-475569?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik0yMCAxMkg1IE0xMSA2bC02IDYgNiA2Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="28" alt="Previous: Setup Guide"></a>
  &nbsp;
  <a href="../README.md"><img src="https://img.shields.io/badge/Home-475569?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Im0zIDEwIDktNyA5IDcgTTUgOXYxMmgxNFY5IE0xMCAyMXYtN2g0djciLz48L3N2Zz4%3D&amp;logoColor=white" height="28" alt="Home"></a>
  &nbsp;
  <a href="WORKFLOWS.md"><img src="https://img.shields.io/badge/Next%3A%20Workflows-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik00IDEyaDE1IE0xMyA2bDYgNi02IDYiLz48L3N2Zz4%3D&amp;logoColor=white" height="28" alt="Next: Workflows"></a>
</p>

A modular, Clean Architecture-inspired FastAPI backend that coordinates AI predictions,
enterprise identity and IT Service Management (ITSM) operations.

> [!NOTE]
> **Architectural principle:** AI recommends; the application validates and authorizes;
> PostgreSQL retains durable platform state; ServiceNow owns the native ITSM lifecycle.
> The companion ServiceNow application is maintained separately.

## Contents

<p align="left">
  <a href="#system-context"><img src="https://img.shields.io/badge/System%20context-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxjaXJjbGUgY3g9IjEyIiBjeT0iMTIiIHI9IjkiLz48cGF0aCBkPSJNMyAxMmgxOCBNMTIgM2MtNSA1LTUgMTMgMCAxOCA1LTUgNS0xMyAwLTE4Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="24" alt="System context"></a>
  &nbsp;
  <a href="#application-layers"><img src="https://img.shields.io/badge/Application%20layers-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Im0xMiAzIDEwIDUtMTAgNUwyIDh6IE0yIDEybDEwIDUgMTAtNSBNMiAxNmwxMCA1IDEwLTUiLz48L3N2Zz4%3D&amp;logoColor=white" height="24" alt="Application layers"></a>
  &nbsp;
  <a href="#request-composition"><img src="https://img.shields.io/badge/Request%20composition-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxyZWN0IHg9IjgiIHk9IjIiIHdpZHRoPSI4IiBoZWlnaHQ9IjYiIHJ4PSIxIi8%2BPHJlY3QgeD0iMiIgeT0iMTYiIHdpZHRoPSI4IiBoZWlnaHQ9IjYiIHJ4PSIxIi8%2BPHJlY3QgeD0iMTQiIHk9IjE2IiB3aWR0aD0iOCIgaGVpZ2h0PSI2IiByeD0iMSIvPjxwYXRoIGQ9Ik0xMiA4djRINnY0IE0xMiAxMmg2djQiLz48L3N2Zz4%3D&amp;logoColor=white" height="24" alt="Request composition"></a>
</p>

<p align="left">
  <a href="#persistence-architecture"><img src="https://img.shields.io/badge/Persistence%20architecture-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxlbGxpcHNlIGN4PSIxMiIgY3k9IjYiIHJ4PSI4IiByeT0iMyIvPjxwYXRoIGQ9Ik00IDZ2MTJjMCAxLjcgMy42IDMgOCAzczgtMS4zIDgtM1Y2IE00IDEyYzAgMS43IDMuNiAzIDggM3M4LTEuMyA4LTMiLz48L3N2Zz4%3D&amp;logoColor=white" height="24" alt="Persistence architecture"></a>
  &nbsp;
  <a href="#ai-architecture"><img src="https://img.shields.io/badge/AI%20architecture-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik0xMiAybDIuNSA3LjVMMjIgMTJsLTcuNSAyLjVMMTIgMjJsLTIuNS03LjVMMiAxMmw3LjUtMi41eiIvPjwvc3ZnPg%3D%3D&amp;logoColor=white" height="24" alt="AI architecture"></a>
  &nbsp;
  <a href="#servicenow-integration"><img src="https://img.shields.io/badge/ServiceNow%20integration-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxyZWN0IHg9IjMiIHk9IjQiIHdpZHRoPSIxOCIgaGVpZ2h0PSI3IiByeD0iMiIvPjxyZWN0IHg9IjMiIHk9IjEzIiB3aWR0aD0iMTgiIGhlaWdodD0iNyIgcng9IjIiLz48cGF0aCBkPSJNNyA3LjVoLjAxIE03IDE2LjVoLjAxIE0xMSA3LjVoNiBNMTEgMTYuNWg2Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="24" alt="ServiceNow integration"></a>
</p>

<p align="left">
  <a href="#problem-management-subsystem"><img src="https://img.shields.io/badge/Problem%20Management%20subsystem-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxyZWN0IHg9IjQiIHk9IjMiIHdpZHRoPSIxNiIgaGVpZ2h0PSIxOCIgcng9IjIiLz48cGF0aCBkPSJNOCA4aDggTTggMTJoNSBNOCAxNmwyIDIgNC00Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="24" alt="Problem Management subsystem"></a>
  &nbsp;
  <a href="#security-and-reliability"><img src="https://img.shields.io/badge/Security%20and%20reliability-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik0xMiAyIDMgNnY2YzAgNSA0IDggOSAxMCA1LTIgOS01IDktMTBWNnogTTggMTJsMyAzIDUtNiIvPjwvc3ZnPg%3D%3D&amp;logoColor=white" height="24" alt="Security and reliability"></a>
  &nbsp;
  <a href="#code-map"><img src="https://img.shields.io/badge/Code%20map-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Im04IDYtNiA2IDYgNiBtOC0xMiA2IDYtNiA2IE0xNCA0bC00IDE2Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="24" alt="Code map"></a>
</p>

---

## System context

```mermaid
flowchart LR
    User["Platform user / reviewer"] -->|"HTTPS / REST"| API
    Agent["ITSM agent / approval reviewer"] --> SNow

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
    SNow -. "Authenticated HTTPS callbacks" .-> API
    SNow --- UI["Companion scoped app<br/>identity and approval dashboards"]
    classDef entry fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    classDef core fill:#E0E7FF,stroke:#4F46E5,color:#1E1B4B,stroke-width:2px
    classDef store fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    classDef external fill:#F3E8FF,stroke:#9333EA,color:#581C87,stroke-width:2px
    class User,Agent,API entry
    class App,Core,Adapter core
    class DB,SNow store
    class AI,Email,UI external
```

The Python repository is a single modular backend, not a distributed microservice deployment.
The companion ServiceNow SDK application is separate from it. It provides the
approval and dashboard experience within ServiceNow. The local ITSM workspace
in [frontend/](../frontend/README.md), Swagger UI and HTTP clients provide entry
points to the backend's APIs.

Companion installation: [ServiceNow application installation preview](https://github.com/ANSH-TAANK/servicenow-ai-platform/releases/tag/servicenow-preview-2026-12-31).
The release includes an update set, configuration, sample data and installation
instructions. Fresh-instance deployment has not yet been validated.

### System-of-record boundaries

| Data | Authoritative location | Why |
| --- | --- | --- |
| Platform login and email verification | PostgreSQL | Durable local application identity |
| Enterprise approval and identity mapping | ServiceNow approval records and synchronized PostgreSQL platform state | ServiceNow makes the enterprise decision; platform access uses verified local state |
| Actual incident and Problem records | ServiceNow | Existing native ITSM lifecycle and audit |
| Approval candidate snapshot and execution checkpoints | PostgreSQL | Reproducible review and recovery |
| AI generation and embedding responses | Provider output consumed by application | Recommendations and evidence, not an authoritative ITSM record |
| Operational dashboards | Companion ServiceNow application using instance records | Displays actual approval/provisioning activity |

---

## Application layers

```mermaid
flowchart TD
    P["Presentation<br/>app/api + schemas"] --> A["Application<br/>app/application"]
    A --> D["Domain<br/>app/domain"]
    A --> I["Infrastructure<br/>app/infrastructure"]
    P --> C["Core / security<br/>app/core"]
    A --> C
    I --> C
    A -.-> APort["Provider contracts<br/>where defined"]
    I -. implements .-> APort
    classDef api fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    classDef app fill:#E0E7FF,stroke:#4F46E5,color:#1E1B4B,stroke-width:2px
    classDef domain fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    classDef infra fill:#F3E8FF,stroke:#9333EA,color:#581C87,stroke-width:2px
    class P api
    class A,C app
    class D,APort domain
    class I infra
```

Arrows represent major collaboration/dependency directions, not an exhaustive import graph.
The implementation uses practical dependency injection and some
application-to-concrete-infrastructure imports. It is not a claim of strict
dependency inversion for every module.

### Design patterns

| Pattern | Architectural purpose | Example |
| --- | --- | --- |
| Dependency injection | Wire dependencies at the API boundary; replace collaborators during testing | [Problem dependencies](../app/api/dependencies/problem.py) |
| Provider abstraction and factory | Switch implementations without changing the central use case | [AI base contracts](../app/infrastructure/ai/base.py), [AI factory](../app/infrastructure/ai/factory.py) |
| Orchestration | Coordinate provider selection, fallback and validation | [AI orchestrator](../app/application/ai/orchestrator.py) |
| Repository | Encapsulate data access and durable workflow transitions | [Candidate repository](../app/infrastructure/database/repositories/problem_candidate.py) |
| Adapter and mapper | Translate external representations into application data and vice versa | [ServiceNow client](../app/infrastructure/servicenow/client.py), [incident mapper](../app/application/incident/mappers/servicenow.py) |
| Policy and validation | Keep authorization and business constraints explicit | [Problem access policy](../app/application/problem/access_policy.py), [creation contract](../app/application/problem/creation_contract.py) |

### Responsibilities by layer

| Layer | Responsibility | Examples |
| --- | --- | --- |
| API | HTTP schemas, request validation, dependency wiring, authorization and response conversion | [endpoints](../app/api/v1/endpoints/), [dependencies](../app/api/dependencies/) |
| Application | Coordinate workflows, apply policy and invoke providers/repositories | [incident service](../app/application/incident/service.py), [Problem execution](../app/application/problem/execution_service.py) |
| Domain | Entities, enums, validation, domain rules | [Problem domain](../app/domain/problem/) |
| Infrastructure | External HTTP, AI providers, persistence, email and templates | [infrastructure](../app/infrastructure/) |
| Core | Settings, constants, lifecycle, logging and security helpers | [core](../app/core/) |
| Request/response contracts and errors | Application-specific request/response models and shared exception handlers | [application](../app/application/), [exceptions](../app/exceptions/) |

---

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
    C->>R: Request + bearer token
    R->>D: Resolve dependencies and access checks
    alt Unauthorized
        D-->>R: Authorization error
        R-->>C: Reject operation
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

This sequence illustrates a protected operation, not every public endpoint.
Routes should stay thin: the application service coordinates the workflow and the
infrastructure layer owns transport-specific handling. FastAPI dependencies supply
the required services and access context rather than having a route construct every
external client itself. [main.py](../app/main.py), [API router](../app/api/router.py), [v1 router](../app/api/v1/router.py) and [lifespan.py](../app/core/lifespan.py) are starting points.

> [!IMPORTANT]
> The project uses synchronous external HTTP/model calls in parts of its implementation
> and asynchronous SQLAlchemy sessions. Async endpoints do not make every nested
> blocking operation non-blocking; this remains a scalability boundary for future hardening.

---

## Persistence architecture

### PostgreSQL entities

```mermaid
flowchart TD
    U[("User")]
    V[("Verification code")]
    A[("User approval")]
    C[("ServiceNow connection")]
    S[("Authentication session")]
    L[("Security rate-limit bucket")]
    E[("Incident resolution event")]
    P[("Problem candidate")]
    X["ServiceNow<br/>external references"]
    U --- V
    U --- A
    U --- C
    U --- P
    U --- S
    U -. identity mapping .-> X
    P -. native Problem reference .-> X
    E -. event correlation .-> X
    classDef storage fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    classDef external fill:#F3E8FF,stroke:#9333EA,color:#581C87,stroke-width:2px
    class U,V,A,C,S,L,E,P storage
    class X external
```

This is a logical data relationship diagram, not a literal foreign-key ERD.
Inspect the ORM definitions and migration scripts for exact columns, constraints and
cardinalities. Some model classes support future extensibility; their presence
does not imply a complete user-facing workflow. Native incidents and Problems
remain authoritative in ServiceNow.

| Concern | Implementation |
| --- | --- |
| Connection management | [engine.py](../app/infrastructure/database/engine.py), [session.py](../app/infrastructure/database/session.py) |
| Declarative model and mixins | [base.py](../app/infrastructure/database/base.py), [mixins.py](../app/infrastructure/database/mixins.py) |
| Models | [models](../app/infrastructure/database/models/) |
| Data access | [repositories](../app/infrastructure/database/repositories/) |
| Schema changes | [Alembic](../alembic/versions/) |

SQLAlchemy provides async ORM/data access and engine/session management;
Alembic manages tracked schema revisions. They solve different problems.
Repository methods encapsulate queries and persistence operations instead of
embedding SQL directly in endpoints.

```mermaid
flowchart TD
    API["Request dependency"] --> Session["Async SQLAlchemy session"]
    App["Application service"] --> Repo["Repository"]
    Repo --> Session
    Session --> Engine["Async database engine"]
    Engine --> Pool["Connection pool"]
    Pool --> PG[("PostgreSQL")]
    Migration["Alembic revisions"] -. schema evolution .-> PG

    classDef api fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    classDef core fill:#E0E7FF,stroke:#4F46E5,color:#1E1B4B,stroke-width:2px
    classDef store fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    class API,App api
    class Repo,Session,Engine,Pool,Migration core
    class PG store
```

The engine manages database connections through its pool; sessions coordinate
units of database work and transaction boundaries. Pool size, overflow, timeout
and recycle behavior are configurable. Alembic evolves the schema separately from
the normal request path.

### Candidate durability

The [ProblemCandidate model](../app/infrastructure/database/models/problem_candidate.py) and [repository](../app/infrastructure/database/repositories/problem_candidate.py) store:

- Instance identity, submitter, review status, reviewer and review notes.
- Serialized snapshot, digest and evidence fingerprint through the snapshot contract.
- Execution correlation/idempotency key, state, native Problem sys_id and number when verified.
- Incident-link recovery information and error state.

A snapshot digest identifies the serialized review artifact; an evidence
fingerprint binds it to supporting incident data. Snapshot identity prevents
registering the same serialized candidate repeatedly within its instance scope.
Repository locking and conditional state transitions coordinate approved execution;
the external write is not part of a PostgreSQL transaction. Durable recovery
records therefore matter as much as the local transaction itself.

The incident-link checkpoint revision is [`5ad72112d5e6`](../alembic/versions/5ad72112d5e6_add_incident_link_checkpoints.py). The security upgrade adds [`71f4a93c2b80`](../alembic/versions/71f4a93c2b80_add_security_rate_limits.py) and [`c84a21e9b6d7`](../alembic/versions/c84a21e9b6d7_add_auth_sessions.py). The verified current head, [`b7e1c2d3f4a5`](../alembic/versions/b7e1c2d3f4a5_add_is_verified_to_users.py), ensures that `users.is_verified` exists on fresh installations while preserving existing verification values.
See [Testing](TESTING.md) for validation and transaction isolation.

---

## AI architecture

AI work is separated into incident classification, historical pattern detection
and Root Cause Analysis (RCA). The pipelines do not share identical fallback
policies.

### Incident classification — provider fallback

```mermaid
flowchart TD
    Input["Natural-language IT issue"] --> Orch["AI orchestrator"]
    Orch --> G["Gemini · configured primary"]
    G -->|"Failure"| O["Ollama · local fallback"]
    O -->|"Failure"| R["Deterministic rules"]
    G -->|"Valid prediction"| Map["Structured prediction"]
    O -->|"Valid prediction"| Map
    R --> Map
    Map --> V["Application validation and routing"]
    V --> SN["ServiceNow incident creation"]

    classDef input fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    classDef ai fill:#F3E8FF,stroke:#9333EA,color:#581C87,stroke-width:2px
    classDef output fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    class Input,Orch input
    class G,O,R ai
    class Map,V,SN output
```

The ordering illustrates the demonstrated Gemini-first configuration,
not every possible provider configuration.

### Historical analysis — detection and RCA

```mermaid
flowchart TD
    H["Eligible resolved / closed incidents"] --> Select{"Configured detector"}
    Select -->|"Standard path"| Hybrid["Resilient pattern detection"]
    Select -->|"Causal detection enabled"| Causal["Gemini causal detection"]
    Hybrid --> E["Lexical and semantic evidence when available"]
    Hybrid -. degradation .-> Basic["Deterministic detection"]
    E --> Patterns["Recurring incident groups"]
    Basic --> Patterns
    Causal --> Patterns
    Patterns --> RCA["RCA orchestrator"]
    RCA --> V["Evidence and creation contract validation"]
    V --> Candidate["Read-only candidate preview"]

    classDef input fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    classDef ai fill:#F3E8FF,stroke:#9333EA,color:#581C87,stroke-width:2px
    classDef core fill:#E0E7FF,stroke:#4F46E5,color:#1E1B4B,stroke-width:2px
    classDef output fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    class H,Select input
    class Hybrid,Causal,E,RCA ai
    class Basic,Patterns,V core
    class Candidate output
```

This diagram shows the successful analysis path; insufficient evidence, provider
failure, duplicate results or ineligible candidates can prevent progression.
It does not imply that every analysis produces a candidate or that candidates are
approved automatically.

| Component | Responsibility |
| --- | --- |
| [AI orchestrator](../app/application/ai/orchestrator.py), [provider factory](../app/infrastructure/ai/factory.py) | Incident prediction and provider selection |
| [Embedding factory](../app/infrastructure/ai/embedding_factory.py), [embedding orchestrator](../app/application/problem/embedding_orchestrator.py) | Vector-provider selection and application-level embedding use |
| [Resilient pattern detector](../app/application/problem/resilient_pattern_detector.py), [hybrid similarity](../app/application/problem/hybrid_similarity.py) | Default detection and graceful degradation |
| [Causal factory](../app/infrastructure/ai/causal_factory.py), [causal pattern detector](../app/application/problem/causal_pattern_detector.py) | Optional evidence-driven pattern matching |
| [RCA factory](../app/infrastructure/ai/rca_factory.py), [RCA orchestrator](../app/application/problem/rca_orchestrator.py) | Separate cause, workaround and remediation analysis |
| [Problem dependencies](../app/api/dependencies/problem.py) | Select and compose the runtime analysis pipeline |

> [!NOTE]
> Causal detection is disabled by default in the environment template. When enabled,
> the documented FastAPI wiring selects the Gemini causal detector with Ollama
> causal fallback disabled. The local causal provider and multi-view similarity
> implementation exist for evaluation; they are not assumed to be active in the
> default runtime pipeline.

AI providers do not own ServiceNow task writes. The application validates results
and invokes the appropriate integration adapter. See [AI Evaluation](AI_EVALUATION.md)
for calibration, provider boundaries and model-specific limitations.

---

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

The demonstrated PDI has [12 configured assignment groups and managers](SETUP_GUIDE.md#configured-assignment-groups-and-managers). Managers are not automatically selected as assignees; eligible membership and validated group references determine the runtime result.

ServiceNow references may arrive as strings or objects with a `value` field. Normalizing them before comparing or writing identifiers prevents false mismatches. Application services use verified sys_ids for reference fields.

The native priority, SLA and Problem lifecycle behavior remain controlled by
the target ServiceNow configuration. The backend does not recreate those
mechanisms in a separate task table.

### Integration boundary

| Operation | Direction | Responsibility |
| --- | --- | --- |
| Identity lookup, incident reads and Problem analysis | Backend → ServiceNow | Retrieve and normalize records through configured REST APIs |
| Incident creation, approval integration, authorized Problem creation and linking | Backend → ServiceNow | Validate payloads, write through dedicated adapters and reconcile uncertain outcomes where supported |
| Approval and resolution events | ServiceNow → backend | Authenticated callbacks arrive through an authorized reachable HTTPS endpoint, such as ngrok for local PDI testing, and update the corresponding platform workflow state |
| Transactional platform messages | Backend → Resend | Verification, manual approval/rejection, incident creation and resolution email attempts |
| Agent assignment and SLA notifications | Within ServiceNow | Native instance notification rules |

### Local callback transport

Outbound backend-to-ServiceNow REST requests and incoming ServiceNow-to-backend
callbacks are separate communication paths. When hosting FastAPI locally,
the cloud PDI needs an authorized reachable HTTPS endpoint to deliver events.
ngrok forwards the incoming HTTPS requests to local FastAPI on port 8000; an
authorized deployed HTTPS backend can accept the same callbacks without ngrok.

```mermaid
flowchart LR
    API["Local FastAPI<br/>127.0.0.1:8000"] -->|"Outbound REST integration"| SN["ServiceNow PDI"]
    SN -->|"Incoming authenticated HTTPS callback"| Tunnel["ngrok / authorized HTTPS gateway"]
    Tunnel -->|"Restricted callback traffic"| API
    API --> Auth["Webhook authentication"]
    Auth --> App["Approval or resolution workflow"]
    App --> DB[("PostgreSQL")]
    App -. "Applicable email attempt" .-> M["Resend"]

    classDef ext fill:#F3E8FF,stroke:#9333EA,color:#581C87,stroke-width:2px
    classDef core fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    classDef store fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    class SN,Tunnel,M ext
    class API,Auth,App core
    class DB store
```

The tunnel is a transport boundary, not a business service, identity provider,
or replacement for webhook authentication. If incoming delivery fails, native
ServiceNow status and the platform's persisted approval or resolution state may
temporarily differ. The applicable callback-triggered email cannot be attempted
for an event that the backend has not received. Outbound native API operations
do not inherently require this tunnel.

Use only an authorized development instance, restrict the exposed routes and
methods at the public ingress, and avoid exposing debug or unrelated endpoints.
See [Setup Guide — ngrok for local ServiceNow callbacks](SETUP_GUIDE.md#ngrok-for-local-servicenow-callbacks)
for the startup and callback configuration procedure.

See [Workflows](WORKFLOWS.md) for the end-to-end user and agent journeys.

---

## Problem Management subsystem

### Analysis and governed execution

```mermaid
flowchart TD
    Hist["Historical incident evidence"] --> S["Read-only analysis"]
    S --> Detect["Pattern detection and RCA"]
    Detect --> Dup["Duplicate screening and candidate contract"]
    Dup --> Snap["Validated candidate snapshot"]
    Snap --> Submit["Authorized submission"]
    Submit --> Review{"Independent human review"}
    Review -->|"Reject"| Stop["No Problem creation"]
    Review -->|"Approve"| Verify["Revalidate digest and current evidence"]
    Verify --> Exec["Create or recover native Problem"]
    Exec --> Links["Link supporting incidents"]
    Links --> Route["Validate and verify routing"]
    Route --> Native["Native human-managed lifecycle"]
    Submit --> DB[("PostgreSQL candidate state")]
    Review --> DB
    Exec --> DB
    Links --> DB

    classDef control fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    classDef evidence fill:#E0E7FF,stroke:#4F46E5,color:#1E1B4B,stroke-width:2px
    classDef governance fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef persist fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    classDef blocked fill:#FEE2E2,stroke:#DC2626,color:#7F1D1D,stroke-width:2px
    class Hist,S control
    class Detect,Dup,Snap,Verify,Route evidence
    class Submit,Review governance
    class DB,Exec,Links,Native persist
    class Stop blocked
```

Analysis makes no ServiceNow writes. Submission and review persist platform
candidate state, and only approved, revalidated execution can initiate native
Problem creation. The native record is subsequently managed through the ServiceNow
Problem lifecycle.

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

### Cross-system consistency and recovery

PostgreSQL and ServiceNow are separate persistence systems. A database rollback
cannot undo an already successful REST write. Execution therefore relies on
correlation identifiers, durable local state, verification and recovery rather
than assuming a distributed atomic transaction.

```mermaid
sequenceDiagram
    autonumber
    participant E as Execution service
    participant DB as PostgreSQL repository
    participant SN as ServiceNow adapter

    E->>DB: Validate approved state and claim execution
    E->>SN: Locate Problem by correlation
    alt Verified existing Problem
        SN-->>E: Existing Problem identity
    else No matching Problem and creation permitted
        E->>SN: Create correlated Problem
        alt Verified creation
            SN-->>E: Problem identity
        else Uncertain response
            E->>SN: Reconcile using correlation and read-back
            SN-->>E: Verified or unresolved outcome
        end
    end
    alt Verified native identity
        E->>DB: Persist Problem reference
        loop Supporting incidents
            E->>SN: Verify or establish association
            SN-->>E: Link result
            E->>DB: Persist link progress
        end
    else Unresolved or conflicting outcome
        E->>DB: Preserve state for reconciliation or review
    end
```

The sequence is a conceptual recovery path. Invalid, conflicting or unverifiable
evidence can stop execution earlier; uncertain links are not treated as successful.
The implementation can require explicit reconciliation rather than creating a
second Problem blindly.

### Routing boundary

Once the native Problem and required incident associations are verified, routing
uses documented root-cause evidence and supporting severity. It validates the
target and references, preserves existing independent ownership, and verifies
remote changes. Individual assignment is conservative; ambiguous or unavailable
member resolution need not prevent valid group-level routing.

Execution and routing results are separate from the native resolution status.
A completed candidate is not proof that a technical fix was deployed. See
[Workflows](WORKFLOWS.md) for the PDI lifecycle demonstration.

---

## Security and reliability

| Boundary | Safeguard |
| --- | --- |
| Client → platform | OAuth2 password-form token endpoint, JWT Bearer validation, persisted session and account-state checks, verified identity and approval checks |
| Platform → ServiceNow | Configured integration identity, validated reference values and instance authorization |
| Submitter → reviewer | Separate permissions and prohibition of self-review |
| Reviewer → execution | Exact digest, current evidence, immutable snapshot and legal execution state |
| External communication | Timeout/error handling; ambiguous writes require verification rather than blind retry |
| Database | Transactional repository operations, locked candidate transitions and test savepoints |
| AI → operational action | Schema/evidence validation; human approval for Problem creation |
| Callbacks → platform | Authorized HTTPS ingress, restricted callback paths and methods, configured webhook authentication |

### Identity and write authorization

```mermaid
flowchart TD
    Login["Obtain JWT at OAuth2 token endpoint"] --> JWT["Protected request: extract and validate Bearer JWT"]
    JWT --> S{"Active session and account?"}
    S -->|"No"| Deny
    S -->|"Yes"| V{"Verified and approved identity?"}
    V -->|"No"| Deny["Reject protected operation"]
    V -->|"Yes"| Role{"Operation-specific policy"}
    Role -->|"Authorized"| Service["Application service"]
    Role -->|"Denied"| Deny
    Service --> Adapter["Configured ServiceNow integration"]
    Adapter --> SN["Authorized native operation"]

    classDef entry fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    classDef policy fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef good fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    classDef stop fill:#FEE2E2,stroke:#DC2626,color:#7F1D1D,stroke-width:2px
    class Login,JWT entry
    class S,V,Role policy
    class Service,Adapter,SN good
    class Deny stop
```

This illustrates a protected ITSM write. The exact checks depend on the endpoint.
Problem submission/review additionally uses explicit authorized platform users
and instance scope, with separate submitter and reviewer permissions.

The platform authentication mechanism uses FastAPI's declared
`OAuth2PasswordBearer` scheme and signed JWT access/refresh tokens.
It is separate from the configured ServiceNow integration identity and
webhook authentication. It does not imply federated SSO.

### Revocable sessions and persistent abuse protection

```mermaid
flowchart LR
    Login["Verified login"] --> Issue["Issue signed JWT pair"]
    Issue --> Sessions[("auth_sessions")]
    Refresh["Refresh token"] --> Lock["Lock session row"]
    Lock --> Current{"Current refresh jti?"}
    Current -->|"Yes"| Rotate["Replace jti and commit"]
    Current -->|"Replay"| Revoke["Revoke session and commit"]
    Logout["Authenticated logout"] --> Revoke
    Access["Protected request"] --> Check["Check session and account state"]
    Sessions --> Check
    Rotate --> Sessions
    Revoke --> Sessions
```

- [AuthSessionService](../app/application/auth/session_service.py) uses a shared session UUID, current refresh token UUID, absolute expiry and optional revocation timestamp. The [model](../app/infrastructure/database/models/auth_session.py) stores metadata, not raw bearer tokens.
- Refresh and logout coordinate through row-level locks. Valid refresh replay commits revocation before raising an error, so request rollback does not resurrect the session.
- [RateLimitService](../app/application/auth/rate_limit.py) uses `security_rate_limits` with scope-specific hashed principal keys, counters and expirations. Reservations commit independently of the protected work. Login limits apply across canonical user IDs; incorrect OTP attempts persist on the issued verification row.
- The shared ServiceNow user lookup rejects unsafe query input and requires a unique active exact-email match. The approval/identity flow also guards account ownership; manual access requests are bound to the verified authenticated account.
- The [HTML renderer](../app/infrastructure/email/renderer.py) performs single-pass escaped substitutions; only the already-rendered local content template is inserted as trusted HTML.

These safeguards incur database access on authenticated requests and rate-limited paths and do not guarantee production-scale throughput. Rate limits are fixed-window policies; hashed keys are pseudonymous rather than anonymized. See [API Reference](API_REFERENCE.md#rate-limits) for the actual limits.

### Approval notification transaction boundary

```mermaid
flowchart LR
    Webhook["Authenticated callback"] --> Tx["Locked approval transaction"]
    Tx --> DB[("Commit decision and identity")]
    DB --> Mail["Best-effort email service"]
    Mail --> Resend["Resend"]
    Mail -->|"Failure"| Log["Log; keep committed state"]
    classDef step fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    classDef okay fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    classDef warn fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    class Webhook,Tx,Mail step
    class DB,Resend okay
    class Log warn
```

[ApprovalService](../app/application/approval/service.py) reuses the existing
[EmailService](../app/infrastructure/email/service.py) through a lazily invoked
factory supplied by [dependency wiring](../app/api/dependencies/approval.py).
The [approval repository](../app/infrastructure/database/repositories/user_approval.py)
locks the approval row before pending-state validation. There is no
distributed transaction with Resend; no persistent email delivery outbox or
automatic retry is implemented for these decision messages.

Password and OTP utilities are in [core/security](../app/core/security/). Logging configuration and error handlers are in [logging.py](../app/core/logging.py) and [handlers.py](../app/exceptions/handlers.py). Do not log tokens, email OTPs or credentials. Incident evidence sent to external models must be authorized.

---

## Code map

A recommended reading order for understanding implementation:

1. [main.py](../app/main.py) → [lifespan.py](../app/core/lifespan.py) → [settings.py](../app/core/settings.py) → [config.py](../app/core/config.py).
2. [auth endpoint](../app/api/v1/endpoints/auth.py) → [authentication service](../app/application/auth/service.py) → [session service](../app/application/auth/session_service.py) → [user repository](../app/infrastructure/database/repositories/user.py).
3. [incident dependencies](../app/api/dependencies/incident.py) → [IncidentService](../app/application/incident/service.py) → [AI orchestrator](../app/application/ai/orchestrator.py) → [ServiceNow assignment](../app/infrastructure/servicenow/assignment_service.py).
4. [Problem endpoint](../app/api/v1/endpoints/problem.py) → [Problem dependencies](../app/api/dependencies/problem.py) → [analysis service](../app/application/problem/service.py).
5. [Creation contract](../app/application/problem/creation_contract.py) → [approval service](../app/application/problem/candidate_approval_service.py) → [repository](../app/infrastructure/database/repositories/problem_candidate.py).
6. [Execution service](../app/application/problem/execution_service.py) → [write adapter](../app/infrastructure/servicenow/problem_write_service.py) → [link adapter](../app/infrastructure/servicenow/incident_link_service.py) → [routing](../app/application/problem/routing_service.py).
7. Read corresponding [tests](../tests/) alongside the implementation to understand negative cases, not only normal requests.

---

<p align="center">
  <a href="SETUP_GUIDE.md"><img src="https://img.shields.io/badge/Previous%3A%20Setup%20Guide-475569?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik0yMCAxMkg1IE0xMSA2bC02IDYgNiA2Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="28" alt="Previous: Setup Guide"></a>
  &nbsp;
  <a href="../README.md"><img src="https://img.shields.io/badge/Home-475569?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Im0zIDEwIDktNyA5IDcgTTUgOXYxMmgxNFY5IE0xMCAyMXYtN2g0djciLz48L3N2Zz4%3D&amp;logoColor=white" height="28" alt="Home"></a>
  &nbsp;
  <a href="WORKFLOWS.md"><img src="https://img.shields.io/badge/Next%3A%20Workflows-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik00IDEyaDE1IE0xMyA2bDYgNi02IDYiLz48L3N2Zz4%3D&amp;logoColor=white" height="28" alt="Next: Workflows"></a>
</p>

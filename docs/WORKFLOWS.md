# 03 · End-to-End Workflows

[![Previous](https://img.shields.io/badge/Previous-Architecture-475569?style=for-the-badge)](ARCHITECTURE.md)
[![Home](https://img.shields.io/badge/README-475569?style=for-the-badge&logo=github)](../README.md)
[![Next](https://img.shields.io/badge/Next-API_Reference-2563EB?style=for-the-badge)](API_REFERENCE.md)

> Follow an enterprise user from registration through incident creation and resolution, then follow historical evidence into a human-approved ServiceNow Problem.

## Contents

- [Identity and enterprise access](#identity-and-enterprise-access)
- [Incident creation](#incident-creation)
- [Resolution and notifications](#resolution-and-notifications)
- [Historical incident analysis](#historical-incident-analysis)
- [RCA and duplicate review](#rca-and-duplicate-review)
- [Candidate governance](#candidate-governance)
- [Execution and reconciliation](#execution-and-reconciliation)
- [Incident association and routing](#incident-association-and-routing)
- [Native Problem lifecycle](#native-problem-lifecycle)
- [Operational analytics](#operational-analytics)

## Identity and enterprise access

```mermaid
flowchart TD
    R["Register platform account"] --> P["Hash password / persist user"]
    P --> OTP["Issue email OTP"]
    OTP --> V{"Verification valid?"}
    V -->|No| Stop["Reject or request valid code"]
    V -->|Yes| Find["Look up ServiceNow identity"]
    Find --> Match{"Eligible identity exists?"}
    Match -->|Yes| Link["Map ServiceNow identity<br/>automatic approval path"]
    Match -->|No| Request["Submit access justification"]
    Request --> Review["Enterprise review in ServiceNow"]
    Review -->|Rejected| Denied["Access denied"]
    Review -->|Approved| Provision["Provision eligible user"]
    Provision --> Callback["Process provisioning callback"]
    Callback --> Link
    Link --> Gate["Approved, verified and mapped platform user"]
    Gate --> Token["Authenticate / obtain JWT"]
    classDef entry fill:#DBEAFE,stroke:#2563EB,color:#172554
    classDef success fill:#DCFCE7,stroke:#16A34A,color:#14532D
    classDef decision fill:#FEF3C7,stroke:#D97706,color:#78350F
    classDef reject fill:#FEE2E2,stroke:#DC2626,color:#7F1D1D
    class R,P,OTP,Find,Request,Provision,Callback entry
    class V,Match,Review decision
    class Link,Gate,Token success
    class Stop,Denied reject
```

### Registration and OTP

The registration API validates account data and uses password hashing rather than storing raw passwords. Email verification creates and persists a hashed code with expiry; the email service delivers the code to the allowed recipient. Successful verification changes the platform user's verified state. Verification and account authorization are different: a user may have a verified email without enterprise permission.

### Existing ServiceNow identity

An eligible existing identity can be associated with the platform user. Store the ServiceNow reference so incident creation can use the correct caller. Automatic approval in this path concerns enterprise platform access, not automatic approval of Problem candidates.

### Manual approval and provisioning

If no eligible identity can be linked, the user supplies an access justification. An enterprise request is routed into the configured ServiceNow approval process. The reviewer can approve or reject. Provisioning and callback synchronization must succeed before the corresponding platform access gate can be satisfied. Do not equate a ServiceNow decision with successful provisioning; callback and provisioning states are separate operational observations.

### Authentication and protected access

JWT access/refresh tokens identify a platform user. Incident access separately checks email verification, linked ServiceNow identity and approval. Problem access adds explicit per-instance authorization, active/non-deleted user checks and submitter/reviewer permissions.

| Source | Responsibility |
| --- | --- |
| [Auth service](../app/application/auth/service.py) | Registration/authentication use cases |
| [Identity service](../app/application/identity/service.py) | Identity linking |
| [Approval service](../app/application/approval/service.py) | Enterprise decision and login eligibility |
| [Approval integration](../app/application/approval/integration.py) | Approval integration coordination |
| [Incident dependencies](../app/api/dependencies/incident.py) | Incident access gate and dependency wiring |
| [Problem access policy](../app/application/problem/access_policy.py) | Instance, account and role checks |

## Incident creation

```mermaid
sequenceDiagram
    autonumber
    actor U as Authorized user
    participant API as Incident endpoint
    participant S as IncidentService
    participant AI as AI orchestrator
    participant R as Routing API
    participant SN as ServiceNow
    participant E as Email service
    U->>API: Natural-language issue + token
    API->>API: Verify incident access
    API->>S: Issue and mapped caller identity
    S->>AI: Request structured prediction
    AI-->>S: Validated provider response
    S->>S: Generate short description / map fields
    S->>R: Suggested group + category + subcategory
    R-->>S: Verified assignment group sys_id
    S->>SN: Inspect group memberships / user active flag
    SN-->>S: Eligible unique user or no direct assignee
    S->>SN: Create incident with verified references
    SN-->>S: Created record number and data
    S->>E: Send confirmation email
    S-->>API: Incident details
    API-->>U: Creation result
```

### Structured incident fields

The AI prediction proposes short description, description, category, subcategory, assignment group, impact and urgency. The service derives/normalizes the short description, maps the prediction to ServiceNow fields and includes the mapped caller.

The scoped resolver receives the suggested group and classification. It returns a verified group reference; the backend does not write an unverified display name as if it were a group sys_id.

The assignment service queries at most two group membership rows. Only one valid member with an active user record qualifies for direct auto-assignment. Zero rows, multiple rows, invalid references or an inactive user leave the group assignment without a selected individual. A separate workload policy would be necessary to choose among multiple agents. An assignee lookup failure is handled conservatively in the incident workflow.

ServiceNow calculates priority using configured rules. In the demonstrated instance, impact 2 and urgency 2 resulted in priority 3. Priority labels, SLA policies and state transitions must be interpreted using the target instance configuration.

**Code:** [IncidentService](../app/application/incident/service.py), [ServiceNow mapping](../app/application/incident/mappers/servicenow.py), [assignment service](../app/infrastructure/servicenow/assignment_service.py).

## Resolution and notifications

```mermaid
flowchart LR
    I["Created incident"] --> Q["Native group and agent ownership"]
    Q --> N["Native assignment notification"]
    Q --> W["Agent investigation / work notes"]
    W --> Res["Resolve in ServiceNow"]
    Res --> Event["Authenticated resolution callback"]
    Event --> Store[("Resolution event persistence")]
    Event --> Email["Resolution email workflow"]
    Q -. configured SLA rules .-> SLA["Warning / breach escalation"]
    classDef work fill:#DBEAFE,stroke:#2563EB,color:#172554
    classDef notify fill:#F3E8FF,stroke:#9333EA,color:#3B0764
    classDef store fill:#DCFCE7,stroke:#16A34A,color:#14532D
    class I,Q,W,Res,Event work
    class N,Email,SLA notify
    class Store store
```

Platform transactional email and native ServiceNow notifications serve different audiences. The backend has confirmation/resolution email services and resolution-event persistence; native assignment and SLA notification configuration lives in ServiceNow. The project does not introduce a custom in-app notification table for these native notifications.

A delivery failure is not evidence that a native task was never created. Inspect the native record and event state before deciding how to recover.

**Code:** [resolution endpoint](../app/api/v1/endpoints/resolution.py), [resolution application service](../app/application/incident/resolution_service.py), [resolution event model](../app/infrastructure/database/models/incident_resolution.py), [email service](../app/infrastructure/email/service.py).

## Historical incident analysis

The Problem Management workflow starts only from eligible historical incidents. It is not an automatic conversion of every incident into a Problem.

```mermaid
flowchart TD
    H["Read historical incident records"] --> F{"Eligible source,<br/>state and time window?"}
    F -->|No| Skip["Exclude"]
    F -->|Yes| Dedup["Deduplicate by sys_id"]
    Dedup --> Pattern["Detect recurring patterns"]
    Pattern --> Count{"At least minimum<br/>supporting incidents?"}
    Count -->|No| Ignore["No candidate"]
    Count -->|Yes| RCA["Analyse documented evidence"]
    RCA --> Screen["Screen against existing Problems"]
    Screen --> Preview["Dry-run result / reviewable candidate"]
    classDef read fill:#DBEAFE,stroke:#2563EB,color:#172554
    classDef check fill:#FEF3C7,stroke:#D97706,color:#78350F
    classDef done fill:#DCFCE7,stroke:#16A34A,color:#14532D
    classDef muted fill:#F1F5F9,stroke:#64748B,color:#334155
    class H,Dedup,Pattern,RCA,Screen read
    class F,Count check
    class Preview done
    class Skip,Ignore muted
```

### Eligibility and scope

The read adapter queries incidents with `u_created_from=fastapi_ai_platform` and state 6 or 7, using recent resolution and closure timestamps. It merges both query sets, deduplicates by sys_id, and sorts by update time. The configured lookback and bounded fetches limit processing; not every incident in a large instance is necessarily examined in one request.

The analysis request defaults to 90 days, minimum five incidents, and a batch size of 100. Minimum support cannot be set below five through this API. With semantic analysis enabled, the resilient detector can use hybrid matching; deterministic fallback remains available. The optional causal branch uses a different evidence-oriented detector.

`POST /api/v1/problems/analyze` is a read-only operation with respect to ServiceNow and candidate registration. It may invoke external AI providers when configured, so read-only does not mean offline or free of data-processing side effects.

## RCA and duplicate review

RCA is based on available historical records, especially documented cause and resolution evidence. An analysis may identify a root cause, only a workaround, or insufficient evidence. Only evidence meeting the creation contract can become an executable candidate.

A **workaround** mitigates symptoms; a **fix recommendation** proposes preventing recurrence. Neither constitutes proof that infrastructure has actually been changed.

Duplicate screening compares existing Problems using symptom, cause, infrastructure and incident-link evidence, with optional semantic and AI-assisted relevance checks. A similar short description is not automatically proof of the same cause. A conflicting existing association is not something AI can override.

| Finding | Workflow handling |
| --- | --- |
| Established duplicate or blocking evidence | Do not create a redundant candidate |
| Clearly distinct evidence | Candidate may proceed to governed submission |
| Residual ambiguity requiring review | Preserve comparisons and existing-Problem inventory fingerprint in the snapshot |
| Insufficient/invalid RCA | Avoid generating an unsupported executable recommendation |

A human reviewer must inspect residual comparisons and explicitly confirm duplicate review when required. The optional AI relevance component does not independently authorize a write.

**Code:** [RCA evidence](../app/application/problem/rca_evidence.py), [duplicate detector](../app/application/problem/duplicate_detector.py), [duplicate relevance](../app/application/problem/duplicate_relevance.py), [duplicate review](../app/application/problem/duplicate_review.py).

## Candidate governance

```mermaid
stateDiagram-v2
    [*] --> Pending: Submit validated snapshot
    Pending --> Approved: Distinct authorized reviewer approves
    Pending --> Rejected: Authorized reviewer rejects
    Pending --> Stale: Relevant evidence changes
    Approved --> Stale: Revalidation fails before creation
    Rejected --> [*]
    Stale --> [*]
    Approved --> [*]: Allowed to attempt controlled execution
    note right of Approved
        Approval is bound
        to an exact snapshot.
    end note
```

Review status and execution status are distinct. The diagram shows conceptual review transitions; repository methods enforce permitted source states and scope.

### Authorization

| Role | Capability |
| --- | --- |
| Normal enterprise-authorized user | Protected incident operations; not automatically a Problem submitter or reviewer |
| Authorized submitter | Analyze/register within configured scope; read their own candidate as permitted |
| Authorized reviewer | View pending candidates, review eligible candidates and coordinate approved execution/reconciliation |
| Native assigned ServiceNow engineer | Investigate and progress the native Problem using permitted ServiceNow roles |

A user in both allowlists must still not review their own candidate. The configured instance must match the explicitly authorized HTTPS URL. Candidate lookup is bound to instance/ownership context; a UUID alone is not authorization.

### Immutable candidate snapshot

The [creation contract](../app/application/problem/creation_contract.py) validates required Problem text, supporting identifiers, root cause, confidence/evidence, optional references, workaround and fix recommendation. It creates an immutable snapshot including a SHA-256 evidence fingerprint. The [snapshot codec](../app/application/problem/snapshot_codec.py) produces the digest that identifies the serialized review artifact.

- Evidence fingerprint → identifies the relevant supporting incident content.
- Snapshot digest → identifies the exact candidate data reviewed, including any residual duplicate evidence.
- Execution idempotency/correlation key → identifies the native creation attempt.

Changing evidence and immediately approving an old snapshot is not equivalent to reviewing current information. The reviewer supplies the expected digest, notes and explicit duplicate confirmation when applicable. The service checks identity and candidate state and prevents self-review.

## Execution and reconciliation

```mermaid
sequenceDiagram
    autonumber
    actor Reviewer
    participant API as Problem API
    participant Exec as Execution service
    participant DB as Candidate repository
    participant SN as ServiceNow
    Reviewer->>API: Execute candidate + expected digest
    API->>Exec: Authorized review context
    Exec->>DB: Lock candidate and check current state
    alt Verified Problem already exists
        DB-->>Exec: Existing native reference
    else New approved execution
        Exec->>SN: Read and revalidate evidence / duplicate inventory
        Exec->>DB: Claim execution and commit CREATING before remote write
        Exec->>SN: Create Problem with correlation identifier
        alt Verified creation response
            Exec->>SN: Read back identity and expected payload
            Exec->>DB: Persist verified Problem reference
        else Uncertain response or remote verification
            Exec->>DB: Preserve uncertain creation state
            Exec-->>API: Reconciliation required
        end
    end
    Exec-->>API: Durable creation outcome
    API-->>Reviewer: Candidate execution status
```

The creation service validates the approved snapshot, expected digest and current supporting evidence. It coordinates competing execution requests with repository locks, records the creation claim before the external POST, and persists the verified native reference on success.

A timeout is not proof of failure: ServiceNow may have created a Problem before the response was lost. Reconciliation looks up the correlation identifier and verifies the matching Problem and payload. No match, ambiguity or unverified data does not authorize blindly issuing another create request. A correlation field is not a remote uniqueness constraint.

### Execution states

```mermaid
flowchart TD
    N["not_started"] -->|"Approved + preflight"| C["creating"]
    N -->|"Evidence or policy invalid"| B["blocked / review required"]
    C -->|"Remote verification"| Created["created"]
    C -->|"Uncertain outcome"| R["reconciliation_required"]
    R -->|"Verified existing record"| Created
    R -->|"No unambiguous record"| R
    Created --> L["linking"]
    L -->|"All verified"| Done["completed"]
    L -->|"Incomplete / conflict"| F["partial_failure"]
    F -->|"Resume eligible linking"| L
    classDef work fill:#DBEAFE,stroke:#2563EB,color:#172554
    classDef warn fill:#FEF3C7,stroke:#D97706,color:#78350F
    classDef success fill:#DCFCE7,stroke:#16A34A,color:#14532D
    class N,C,L work
    class B,R,F warn
    class Created,Done success
```

This is a conceptual recovery map of the persisted execution enum. The exact allowed transitions, failure handling and review state are implemented in [execution_service.py](../app/application/problem/execution_service.py), [problem_candidate.py](../app/infrastructure/database/repositories/problem_candidate.py) and [enums.py](../app/domain/problem/enums.py). Never manually force an uncertain candidate to not_started to make it execute again.

## Incident association and routing

### Checkpointed incident linking

After creation is verified, the executor associates the approved supporting incidents with the native Problem. It verifies existing links before writing, preserves incidents linked elsewhere, verifies successful associations and persists progress. Partial completion can resume eligible association work without another Problem creation.

### Cause-based routing

```mermaid
flowchart TD
    P["Verified native Problem and linked incidents"] --> T{"Existing group?"}
    T -->|Yes| A["already_assigned<br/>Preserve ownership"]
    T -->|No| State{"New and no independent assignee?"}
    State -->|No| Review["review_required"]
    State -->|Yes| Predict["Classify documented root cause"]
    Predict --> Group["Resolve verified group"]
    Group --> Member{"Exactly one eligible member?"}
    Member -->|Yes| Both["Group + assignee"]
    Member -->|No| Only["Group only"]
    Both --> Severity["Add valid missing category<br/>and default severity if eligible"]
    Only --> Severity
    Severity --> Check{"Current Problem unchanged?"}
    Check -->|No| Review
    Check -->|Yes| Patch["Update fields / native priority"]
    Patch --> Verify{"Read-back matches?"}
    Verify -->|No| Review
    Verify -->|Yes| Success["assigned"]
    classDef entry fill:#DBEAFE,stroke:#2563EB,color:#172554
    classDef decision fill:#FEF3C7,stroke:#D97706,color:#78350F
    classDef done fill:#DCFCE7,stroke:#16A34A,color:#14532D
    class P,Predict,Group,Both,Only,Severity,Patch entry
    class T,State,Member,Check,Verify,Review decision
    class Success,A done
```

Routing uses the documented cause, not the most common historical assignment group. It validates Problem identity (sys_id, number, correlation), scope and supporting incidents. It preserves an existing group and independently selected agent or Problem already in investigation. It fills category only when empty and only using a valid native Problem category.

For initial severity, it validates linked evidence and selects the strongest supporting incident by ascending numeric priority, then impact and urgency, with sys_id as a tie-breaker. It copies the impact/urgency pair from that incident only when the current pair is the default 3/3. Native ServiceNow calculates priority. It does not combine impact and urgency independently from unrelated incident rows.

The service re-reads the target before PATCH and verifies the result afterward, even when the update response is uncertain. This reduces overwrites and ambiguous outcomes; it is not a fully atomic cross-system compare-and-swap.

Assignment results are separate from creation/link completion. If no individual qualifies, the verified group can still be assigned; a successful group route does not imply an individual was assigned.

**Code:** [incident link service](../app/infrastructure/servicenow/incident_link_service.py), [Problem routing service](../app/application/problem/routing_service.py).

## Native Problem lifecycle

```mermaid
flowchart LR
    N["New<br/>101"] --> A["Assess<br/>102"]
    A --> R["Root Cause Analysis<br/>103"]
    R --> F["Fix in Progress<br/>104"]
    F --> S["Resolved<br/>106"]
    S --> C["Closed<br/>107"]
    classDef init fill:#DBEAFE,stroke:#2563EB,color:#172554
    classDef human fill:#F3E8FF,stroke:#9333EA,color:#3B0764
    classDef done fill:#DCFCE7,stroke:#16A34A,color:#14532D
    class N init
    class A,R,F human
    class S,C done
```

These state values match the demonstrated Problem model and project enum, not a universal guarantee for every configurable instance. After routing, the assigned engineer reviews the five linked incidents and suggested RCA, records work notes, confirms, investigates, performs or coordinates approved remediation, and progresses the record in ServiceNow with native permissions.

### Demonstration: PRB0040003

| Evidence | Result |
| --- | --- |
| Incidents | INC0010071–INC0010075, resolved historical records |
| Documented cause | Retired DNS endpoint records remained cached on worker nodes after migration |
| Initial workaround | Flush or refresh local resolver cache |
| Proposed fix | Review DNS TTLs before endpoint migrations; automate cache invalidation where appropriate |
| Native Problem | PRB0040003 |
| Association | 5/5 incidents |
| Routing | Network Support; eligible unique active member |
| Severity | Impact 2, urgency 2, priority 3 |
| Repeat execution | Same Problem, routing status already_assigned |
| Agent handoff | Native assignment notification, authorized workspace access and work notes |
| Native lifecycle result | Closed after simulated remediation |

**Important:** The record and work notes explicitly described a PDI simulation. There was no real infrastructure deployment, DNS change or independent technical validation of a fix.

## Operational analytics

The companion ServiceNow application provides access-request dashboards, review and operational analytics using recorded workflow state. The analytics design includes a configurable date filter; median and P95 decision time; callback/provisioning failure rates; oldest pending request; lifecycle funnel conversions; reliability by step; and time trends.

These metrics observe access request workflows, not AI model accuracy. They should be derived from actual eligible records in the selected time window. Definitions, denominator and handling of pending or incomplete states must be consistent. The companion frontend implementation is not part of this Python repository.

---

[![Previous](https://img.shields.io/badge/Previous-Architecture-475569?style=for-the-badge)](ARCHITECTURE.md)
[![Home](https://img.shields.io/badge/README-475569?style=for-the-badge&logo=github)](../README.md)
[![Next](https://img.shields.io/badge/Next-API_Reference-2563EB?style=for-the-badge)](API_REFERENCE.md)

# 03 · End-to-End Workflows

<p align="center">
  <a href="ARCHITECTURE.md"><img src="https://img.shields.io/badge/Previous%3A%20Architecture-475569?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik0yMCAxMkg1IE0xMSA2bC02IDYgNiA2Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="28" alt="Previous: Architecture"></a>
  &nbsp;
  <a href="../README.md"><img src="https://img.shields.io/badge/Home-475569?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Im0zIDEwIDktNyA5IDcgTTUgOXYxMmgxNFY5IE0xMCAyMXYtN2g0djciLz48L3N2Zz4%3D&amp;logoColor=white" height="28" alt="Home"></a>
  &nbsp;
  <a href="API_REFERENCE.md"><img src="https://img.shields.io/badge/Next%3A%20API%20Reference-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik00IDEyaDE1IE0xMyA2bDYgNi02IDYiLz48L3N2Zz4%3D&amp;logoColor=white" height="28" alt="Next: API Reference"></a>
</p>

Follow an enterprise user from registration through incident creation and
resolution, then follow historical evidence into a human-approved native
ServiceNow Problem.

> [!NOTE]
> Platform authentication, enterprise access approval, AI analysis, candidate
> approval, native task creation and native technical resolution are distinct
> milestones. Success in one does not automatically prove success in the others.

## Contents

<p align="left">
  <a href="#identity-and-enterprise-access"><img src="https://img.shields.io/badge/Identity%20and%20enterprise%20access-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxjaXJjbGUgY3g9IjEyIiBjeT0iOCIgcj0iNCIvPjxwYXRoIGQ9Ik00IDIxdi0yYTggOCAwIDAgMSAxNiAwdjIiLz48L3N2Zz4%3D&amp;logoColor=white" height="24" alt="Identity and enterprise access"></a>
  &nbsp;
  <a href="#incident-creation"><img src="https://img.shields.io/badge/Incident%20creation-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxyZWN0IHg9IjQiIHk9IjMiIHdpZHRoPSIxNiIgaGVpZ2h0PSIxOCIgcng9IjIiLz48cGF0aCBkPSJNMTIgN3Y2IE0xMiAxN2guMDEiLz48L3N2Zz4%3D&amp;logoColor=white" height="24" alt="Incident creation"></a>
  &nbsp;
  <a href="#resolution-and-notifications"><img src="https://img.shields.io/badge/Resolution%20and%20notifications-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik00IDE3aDE2bC0yLTNWOWE2IDYgMCAwIDAtMTIgMHY1eiBNMTAgMjBoNCIvPjwvc3ZnPg%3D%3D&amp;logoColor=white" height="24" alt="Resolution and notifications"></a>
</p>

<p align="left">
  <a href="#historical-incident-analysis"><img src="https://img.shields.io/badge/Historical%20incident%20analysis-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxjaXJjbGUgY3g9IjEwIiBjeT0iMTAiIHI9IjYiLz48cGF0aCBkPSJtMTUgMTUgNSA1Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="24" alt="Historical incident analysis"></a>
  &nbsp;
  <a href="#rca-and-duplicate-review"><img src="https://img.shields.io/badge/RCA%20and%20duplicate%20review-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik0xMiAybDIuNSA3LjVMMjIgMTJsLTcuNSAyLjVMMTIgMjJsLTIuNS03LjVMMiAxMmw3LjUtMi41eiIvPjwvc3ZnPg%3D%3D&amp;logoColor=white" height="24" alt="RCA and duplicate review"></a>
  &nbsp;
  <a href="#candidate-governance"><img src="https://img.shields.io/badge/Candidate%20governance-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik0xMiAyIDMgNnY2YzAgNSA0IDggOSAxMCA1LTIgOS01IDktMTBWNnogTTggMTJsMyAzIDUtNiIvPjwvc3ZnPg%3D%3D&amp;logoColor=white" height="24" alt="Candidate governance"></a>
</p>

<p align="left">
  <a href="#execution-and-reconciliation"><img src="https://img.shields.io/badge/Execution%20and%20reconciliation-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxyZWN0IHg9IjgiIHk9IjIiIHdpZHRoPSI4IiBoZWlnaHQ9IjYiIHJ4PSIxIi8%2BPHJlY3QgeD0iMiIgeT0iMTYiIHdpZHRoPSI4IiBoZWlnaHQ9IjYiIHJ4PSIxIi8%2BPHJlY3QgeD0iMTQiIHk9IjE2IiB3aWR0aD0iOCIgaGVpZ2h0PSI2IiByeD0iMSIvPjxwYXRoIGQ9Ik0xMiA4djRINnY0IE0xMiAxMmg2djQiLz48L3N2Zz4%3D&amp;logoColor=white" height="24" alt="Execution and reconciliation"></a>
  &nbsp;
  <a href="#incident-association-and-routing"><img src="https://img.shields.io/badge/Incident%20association%20and%20routing-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik0xMCAxM2E0IDQgMCAwIDAgNiAwbDQtNGE0IDQgMCAwIDAtNi02bC0yIDIgTTE0IDExYTQgNCAwIDAgMC02IDBsLTQgNGE0IDQgMCAwIDAgNiA2bDItMiIvPjwvc3ZnPg%3D%3D&amp;logoColor=white" height="24" alt="Incident association and routing"></a>
</p>

<p align="left">
  <a href="#native-problem-lifecycle"><img src="https://img.shields.io/badge/Native%20Problem%20lifecycle-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxjaXJjbGUgY3g9IjEyIiBjeT0iMTIiIHI9IjkiLz48cGF0aCBkPSJtOCAxMiAzIDMgNS02Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="24" alt="Native Problem lifecycle"></a>
  &nbsp;
  <a href="#operational-analytics"><img src="https://img.shields.io/badge/Operational%20analytics-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik00IDN2MTdoMTcgTTggMTZ2LTUgTTEzIDE2VjcgTTE4IDE2VjQiLz48L3N2Zz4%3D&amp;logoColor=white" height="24" alt="Operational analytics"></a>
</p>

### End-to-end journey

```mermaid
flowchart TD
    U["Register and verify email"] --> A["Enterprise access and identity mapping"]
    A --> I["AI-assisted incident intake"]
    I --> N["Native assignment and resolution"]
    N --> H["Eligible historical incident evidence"]
    H --> P["Pattern detection and RCA"]
    P --> G["Independent candidate review"]
    G --> E["Verified Problem creation and linking"]
    E --> L["Human-managed native Problem lifecycle"]

    classDef entry fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    classDef ai fill:#F3E8FF,stroke:#9333EA,color:#581C87,stroke-width:2px
    classDef governance fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef native fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    class U,H entry
    class I,P ai
    class A,G governance
    class N,E,L native
```

The journey is conceptual: historical incident analysis is a controlled,
separately invoked operation, not an automatic background job triggered by
every incident resolution.

---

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
    Match -->|No| Request["Login and submit own access justification"]
    Request --> Review["Enterprise review in ServiceNow"]
    Review -->|Rejected| Denied["Access denied"]
    Review -->|Approved| Provision["Provision eligible user"]
    Provision --> Callback["Process provisioning callback"]
    Callback --> Sync{"Provisioning and mapping verified?"}
    Sync -->|No| Pending["Access remains unavailable"]
    Sync -->|Yes| Link
    Link --> Gate["Approved, verified and mapped platform user"]
    Gate --> Token["Protected access with valid JWT and session"]
    classDef entry fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    classDef success fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    classDef decision fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef reject fill:#FEE2E2,stroke:#DC2626,color:#7F1D1D,stroke-width:2px
    class R,P,OTP,Find,Request,Provision,Callback entry
    class V,Match,Review,Sync decision
    class Link,Gate,Token success
    class Stop,Denied,Pending reject
```

### Registration and OTP

The registration API validates account data and uses password hashing rather than storing raw passwords. Email verification creates and persists a hashed code with expiry; the email service delivers the code to the allowed recipient. Five wrong attempts lock the issued code; eligible resend rotates it after the cooldown and within the resend batch limit. Successful verification changes the platform user's verified state. Verification and account authorization are different: a user may have a verified email without enterprise permission.

### Existing ServiceNow identity

An eligible existing identity can be associated with the platform user only after the constrained lookup returns a unique active exact-email match, with valid reference and ownership checks. Store the ServiceNow reference so incident creation can use the correct caller. Automatic approval in this path concerns enterprise platform access, not automatic approval of Problem candidates.

### Manual approval and provisioning

If no eligible identity can be linked, the verified user signs in and submits an access justification with a bearer token. The supplied email must match that authenticated account. A platform login alone does not grant enterprise permissions. An enterprise request is routed into the configured ServiceNow approval process. The reviewer can approve or reject. Provisioning and callback synchronization must succeed before the corresponding platform access gate can be satisfied. Do not equate a ServiceNow decision with successful provisioning; callback and provisioning states are separate operational observations.

### Local callback delivery

For a locally running backend, the PDI sends its authenticated callback to
the authorized public HTTPS endpoint (ngrok during the local demonstration),
which forwards the request to FastAPI on port 8000. The ServiceNow callback
target must use the current HTTPS base URL and the exact mounted endpoint
path; the configured webhook credential must match the backend.

```mermaid
sequenceDiagram
    participant SN as ServiceNow PDI
    participant T as ngrok HTTPS endpoint
    participant API as FastAPI local backend
    participant DB as PostgreSQL
    participant Mail as Resend
    SN->>T: Authenticated decision callback
    T->>API: Forward callback
    API->>API: Authenticate and validate
    API->>DB: Commit eligible decision
    DB-->>API: Commit confirmed
    API->>Mail: Attempt applicable decision email
    API-->>T: Callback result
    T-->>SN: HTTP result
```

If the tunnel or backend is offline and no alternate authorized reachable
endpoint exists, the PDI decision can exist without successful platform
synchronization. Neither the callback-driven state update nor the post-commit
decision notification can be triggered by an event that never arrives.
Check the PDI's provisioning and callback outcomes separately; follow its
configured recovery procedure rather than repeating approvals or resetting
records. See [Setup Guide — ngrok for local ServiceNow callbacks](SETUP_GUIDE.md#ngrok-for-local-servicenow-callbacks).

### Manual decision notifications

The existing authenticated ServiceNow callback processes manual enterprise
approval and rejection. The application locks the target approval row,
validates that it is still pending, links the ServiceNow identity for an
approved callback with a supplied user sys_id, and commits the corresponding
approval/rejection state. It then retrieves the persisted recipient and
attempts the decision email through the existing Resend service.

```mermaid
flowchart TD
    Callback["Authenticated manual decision callback"] --> Lock["Lock and validate pending approval"]
    Lock -->|"Approved"| A["Set approved and link ServiceNow identity"]
    Lock -->|"Rejected"| R["Record rejection and reason"]
    Lock -->|"Already processed / invalid"| Stop["Reject callback; no email"]
    A --> Commit["Commit platform decision"]
    R --> Commit
    Commit --> Mail["Render and attempt decision email"]
    Mail -->|"Accepted by provider"| Done["Return callback success"]
    Mail -->|"Delivery attempt failed"| Log["Log failure; preserve committed decision"]
    Log --> Done
    classDef step fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    classDef good fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    classDef stop fill:#FEE2E2,stroke:#DC2626,color:#7F1D1D,stroke-width:2px
    classDef warn fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    class Callback,Lock,A,R,Mail step
    class Commit,Done good
    class Stop stop
    class Log warn
```

The prior decision is protected against repeat processing by the row lock and
pending-state validation. Email delivery is best-effort and is not transactionally
atomic with the database commit; failed delivery is logged, not automatically
retried. This path applies to manual decision callbacks, not automatic approval
for already eligible users.

**Code:** [approval callback service](../app/application/approval/service.py),
[approval repository](../app/infrastructure/database/repositories/user_approval.py),
[approval dependency](../app/api/dependencies/approval.py),
[decision email tests](../tests/test_approval_decision_email.py).

### Authentication and protected access

OAuth2 password-form authentication uses `POST /api/v1/auth/token`. The
FastAPI `OAuth2PasswordBearer` dependency extracts the JWT access token;
the API validates the JWT and checks the persisted session and active, verified, non-deleted platform user. Incident access
separately checks email verification, linked ServiceNow identity and approval.
Problem access adds explicit per-instance authorization, active/non-deleted
user checks and submitter/reviewer permissions. Authentication alone does not
grant permission to create an incident or execute a Problem candidate.

Each login creates an independent session family. Refresh rotates the refresh token while preserving the session's original expiration; using an already rotated token revokes that family. Logout revokes the current family even if another login exists. The shared PostgreSQL abuse controls protect registration, login, OTP, refresh, and incident creation. See [API Reference](API_REFERENCE.md#refresh-and-logout) for response contracts and [Testing](TESTING.md#security-hardening-validation) for verified results.

### Enterprise approval interface

The separately maintained ServiceNow companion application provides the human
review experience. The dashboard summarizes access requests and integration
status; the request detail view exposes the review decision separately from
provisioning and callback status.

<p align="center">
  <a href="assets/screenshots/approval-dashboard.webp">
    <img src="assets/screenshots/approval-dashboard.webp" alt="Identity Management Dashboard showing request totals, status and recent activity" width="900">
  </a>
</p>

<p align="center"><sub>Figure 1 · PDI identity management dashboard — operational status and pending requests.</sub></p>

<details>
<summary><strong>View approval request details and approved-request list</strong></summary>

<p align="center">
  <a href="assets/screenshots/approval-request-details.webp">
    <img src="assets/screenshots/approval-request-details.webp" alt="Enterprise approval request detail with reviewer actions and distinct approval, provisioning and callback statuses" width="900">
  </a>
</p>

<p align="center"><sub>Figure 2 · Manual approval review, with separate workflow statuses.</sub></p>

<p align="center">
  <a href="assets/screenshots/approval-requests.webp">
    <img src="assets/screenshots/approval-requests.webp" alt="Approved requests view with search, filtering and individual record status" width="900">
  </a>
</p>

<p align="center"><sub>Figure 3 · Approval request history with search and status filtering.</sub></p>

</details>

These are PDI demonstration screens, not a live dashboard in this backend
repository. Publish only redacted screenshots containing approved demonstration
data.

| Source | Responsibility |
| --- | --- |
| [Auth service](../app/application/auth/service.py) | Registration/authentication use cases |
| [Identity service](../app/application/identity/service.py) | Identity linking |
| [Approval service](../app/application/approval/service.py) | Enterprise decision and login eligibility |
| [Approval integration](../app/application/approval/integration.py) | Approval integration coordination |
| [Incident dependencies](../app/api/dependencies/incident.py) | Incident access gate and dependency wiring |
| [Problem access policy](../app/application/problem/access_policy.py) | Instance, account and role checks |

---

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
    S->>E: Invoke confirmation email workflow
    S-->>API: Incident details
    API-->>U: Creation result
```

### Incident intake example

For an authorized user, the natural-language input can describe the symptoms
rather than supply all ITSM fields manually.

```json
{
  "issue": "Inventory synchronization requests are timing out after a service endpoint migration."
}
```

Submit the request through the protected incident API with a valid bearer token
and mapped caller. See [API Reference](API_REFERENCE.md) for the endpoint and
request/response schema. The model output is a recommendation; a reported symptom
does not independently establish root cause.

### Structured incident fields

The AI prediction proposes short description, description, category, subcategory, assignment group, impact and urgency. The service derives/normalizes the short description, maps the prediction to ServiceNow fields and includes the mapped caller.

The scoped resolver receives the suggested group and classification. It returns a verified group reference; the backend does not write an unverified display name as if it were a group sys_id.

The original lab used [12 assignment groups and their configured managers](SETUP_GUIDE.md#configured-assignment-groups-and-managers). The manager reference does not override membership eligibility.

The assignment service queries at most two group membership rows. Only one valid member with an active user record qualifies for direct auto-assignment. Zero rows, multiple rows, invalid references or an inactive user leave the group assignment without a selected individual. A separate workload policy would be necessary to choose among multiple agents. An assignee lookup failure is handled conservatively in the incident workflow.

ServiceNow calculates priority using configured rules. In the demonstrated
instance, impact 2 and urgency 2 resulted in priority 3. Priority labels, SLA
policies and state transitions must be interpreted using the target instance
configuration.

| Field | Responsibility |
| --- | --- |
| Incident description and classification | AI prediction, application mapping and validation |
| Caller | Verified ServiceNow identity associated with the platform user |
| Assignment group | Resolved against the target ServiceNow configuration |
| Assigned to | Only a valid, uniquely eligible active group member when available |
| Impact and urgency | Validated predicted severity values |
| Priority and SLA | Native ServiceNow logic |
| Source marker | Platform-created incident tracking via `u_created_from` |

**Code:** [IncidentService](../app/application/incident/service.py), [ServiceNow mapping](../app/application/incident/mappers/servicenow.py), [assignment service](../app/infrastructure/servicenow/assignment_service.py).

---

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
    classDef work fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    classDef notify fill:#F3E8FF,stroke:#9333EA,color:#581C87,stroke-width:2px
    classDef store fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    class I,Q,W,Res,Event work
    class N,Email,SLA notify
    class Store store
```

Platform transactional email and native ServiceNow notifications serve different audiences. The backend has confirmation/resolution email services and resolution-event persistence; native assignment and SLA notification configuration lives in ServiceNow. The project does not introduce a custom in-app notification table for these native notifications.

> [!IMPORTANT]
> A delivery failure is not evidence that a native task was never created.
> Inspect the native record and event state before deciding how to recover.
> Do not recreate an incident simply because a notification was not delivered.

**Code:** [resolution endpoint](../app/api/v1/endpoints/resolution.py), [resolution application service](../app/application/incident/resolution_service.py), [resolution event model](../app/infrastructure/database/models/incident_resolution.py), [email service](../app/infrastructure/email/service.py).

---

The same incoming HTTPS transport is needed for live incident-resolution
callbacks when FastAPI is local. A native incident may be resolved while
the local event and applicable email remain unprocessed if the callback
could not reach the backend. Check the sender's result and stored event
before recovery. Native assignment and SLA notifications are independent of
the local callback tunnel. See the [ngrok setup](SETUP_GUIDE.md#ngrok-for-local-servicenow-callbacks)
for local demonstration prerequisites.

### Transactional email notifications

The shared renderer escapes untrusted template context values before inserting the rendered local HTML into the base layout. The redundant document title was removed from the base template to avoid repeated subject display in mail viewers. Existing screenshots document the earlier PDI demonstrations; their appearance may differ slightly from the current template.

The backend and ServiceNow native notifications have distinct responsibilities.
Resend is used for platform transactional messages; it is not a replacement
for native ServiceNow assignment or SLA notifications.

| Email | Trigger | Template |
| --- | --- | --- |
| Account verification | Registration/verification workflow | [verification.html](../app/infrastructure/email/templates/verification.html) |
| Enterprise approval | Accepted manual approved callback, after commit | [access_approved.html](../app/infrastructure/email/templates/access_approved.html) |
| Enterprise rejection | Accepted manual rejected callback, after commit | [access_rejected.html](../app/infrastructure/email/templates/access_rejected.html) |
| Incident creation | Successful native incident creation workflow | [incident_created.html](../app/infrastructure/email/templates/incident_created.html) |
| Incident resolution | Authenticated resolution-event workflow | [incident_resolution.html](../app/infrastructure/email/templates/incident_resolution.html) |

<details>
<summary><strong>View all five delivered email examples</strong></summary>

<table align="center">
  <tr>
    <td align="center" valign="top"><a href="assets/screenshots/email-verification.webp"><img src="assets/screenshots/email-verification.webp" alt="Account email verification (OTP)" width="350"></a><br><sub>Account email verification (OTP)</sub></td>
    <td align="center" valign="top"><a href="assets/screenshots/access-approved-email.webp"><img src="assets/screenshots/access-approved-email.webp" alt="Enterprise access approved" width="350"></a><br><sub>Enterprise access approved</sub></td>
  </tr>
  <tr>
    <td align="center" valign="top"><a href="assets/screenshots/access-rejected-email.webp"><img src="assets/screenshots/access-rejected-email.webp" alt="Enterprise access rejected" width="350"></a><br><sub>Enterprise access rejected</sub></td>
    <td align="center" valign="top"><a href="assets/screenshots/incident-created-email.webp"><img src="assets/screenshots/incident-created-email.webp" alt="Incident creation confirmation" width="350"></a><br><sub>Incident creation confirmation</sub></td>
  </tr>
  <tr>
    <td align="center" valign="top"><a href="assets/screenshots/incident-resolved-email.webp"><img src="assets/screenshots/incident-resolved-email.webp" alt="Incident resolution event notification" width="350"></a><br><sub>Incident resolution event notification</sub></td>
    <td></td>
  </tr>
</table>

</details>

Approval and rejection emails were received in the controlled PDI smoke test
on 24 December 2026 for APR0001132 and APR0001133. The resolution email is a
lab notification example, not evidence that a real infrastructure repair
was completed. Examples must be published using approved demonstration data
with OTPs, personal details and sensitive content redacted.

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
    classDef read fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    classDef check fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef done fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    classDef muted fill:#F1F5F9,stroke:#64748B,color:#334155,stroke-width:2px
    class H,Dedup,Pattern,RCA,Screen read
    class F,Count check
    class Preview done
    class Skip,Ignore muted
```

### Eligibility and scope

The read adapter queries incidents with `u_created_from=fastapi_ai_platform` and state 6 or 7, using recent resolution and closure timestamps. It merges both query sets, deduplicates by sys_id, and sorts by update time. The configured lookback and bounded fetches limit processing; not every incident in a large instance is necessarily examined in one request.

The analysis request defaults to 90 days, minimum five incidents, and a batch
size of 100. Minimum support cannot be set below five through this API.
With semantic analysis enabled, the resilient detector can use hybrid matching;
deterministic fallback remains available. The optional causal branch uses a
different evidence-oriented detector.

Example body for `POST /api/v1/problems/analyze` with authorized access:

```json
{
  "lookback_days": 90,
  "minimum_incidents": 5,
  "batch_size": 100
}
```

| Field | Default | API constraint |
| --- | ---: | --- |
| `lookback_days` | 90 | 1–3,650 |
| `minimum_incidents` | 5 | At least 5 |
| `batch_size` | 100 | 1–1,000 |

An eligible set of five incidents does not guarantee a pattern; the incidents
must also satisfy the detector and evidence requirements.

`POST /api/v1/problems/analyze` is a read-only operation with respect to
ServiceNow and candidate registration. It may invoke external AI providers when
configured, so read-only does not mean offline or free of data-processing side
effects.

**Code:** [historical incident adapter](../app/infrastructure/servicenow/problem_service.py),
[analysis service](../app/application/problem/service.py),
[Problem dependencies](../app/api/dependencies/problem.py). See
[AI Evaluation](AI_EVALUATION.md) for model selection and similarity calibration.

---

## RCA and duplicate review

RCA is based on available historical records, especially documented cause and resolution evidence. An analysis may identify a root cause, only a workaround, or insufficient evidence. Only evidence meeting the creation contract can become an executable candidate.

A **workaround** mitigates symptoms; a **fix recommendation** proposes preventing
recurrence. Neither constitutes proof that infrastructure has actually been changed.

```mermaid
flowchart TD
    E["Supporting incident evidence"] --> RCA["RCA analysis"]
    RCA --> V{"Evidence supports executable candidate?"}
    V -->|"No"| Stop["Retain analysis without executable candidate"]
    V -->|"Yes"| D["Compare existing Problems"]
    D --> Match{"Duplicate or conflicting evidence?"}
    Match -->|"Blocking"| Block["Prevent redundant creation"]
    Match -->|"Residual ambiguity"| Review["Preserve evidence for explicit reviewer confirmation"]
    Match -->|"Clearly distinct"| Ready["Validated review snapshot"]
    Review --> Ready

    classDef ai fill:#F3E8FF,stroke:#9333EA,color:#581C87,stroke-width:2px
    classDef choice fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef blocked fill:#FEE2E2,stroke:#DC2626,color:#7F1D1D,stroke-width:2px
    classDef good fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    class E,RCA,D ai
    class V,Match,Review choice
    class Stop,Block blocked
    class Ready good
```

Duplicate screening compares existing Problems using symptom, cause, infrastructure and incident-link evidence, with optional semantic and AI-assisted relevance checks. A similar short description is not automatically proof of the same cause. A conflicting existing association is not something AI can override.

| Finding | Workflow handling |
| --- | --- |
| Established duplicate or blocking evidence | Do not create a redundant candidate |
| Clearly distinct evidence | Candidate may proceed to governed submission |
| Residual ambiguity requiring review | Preserve comparisons and existing-Problem inventory fingerprint in the snapshot |
| Insufficient/invalid RCA | Avoid generating an unsupported executable recommendation |

A human reviewer must inspect residual comparisons and explicitly confirm duplicate review when required. The optional AI relevance component does not independently authorize a write.

**Code:** [RCA evidence](../app/application/problem/rca_evidence.py), [duplicate detector](../app/application/problem/duplicate_detector.py), [duplicate relevance](../app/application/problem/duplicate_relevance.py), [duplicate review](../app/application/problem/duplicate_review.py).

---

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

Review status and execution status are distinct. The diagram shows conceptual
review transitions; repository methods enforce permitted source states and scope.
These are platform candidate states, not native ServiceNow Problem states.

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

Changing evidence and immediately approving an old snapshot is not equivalent to
reviewing current information. The reviewer supplies the expected digest, decision
information and explicit duplicate confirmation when applicable. The service checks
identity and candidate state and prevents self-review.

### Governed API journey

| Step | Operation | Effect |
| --- | --- | --- |
| Analyze | `POST /api/v1/problems/analyze` | Preview eligible patterns and evidence without ServiceNow writes |
| Submit | `POST /api/v1/problems/candidates/submit` | Register the validated snapshot for review |
| Inspect | `GET /api/v1/problems/candidates/pending` or candidate detail | Review current state and snapshot evidence |
| Decide | Candidate `/approve` or `/reject` | Persist a decision against the expected snapshot |
| Execute | Candidate `/execute` | Attempt authorized creation, association and routing |
| Reconcile | Candidate `/reconcile` | Recover uncertain creation using verified identity |

Candidate-specific paths require the candidate UUID. See [API Reference](API_REFERENCE.md)
for exact request and response contracts. An approved candidate does not cause an
automatic write merely through being viewed or approved.

---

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
        end
    end
    Exec-->>API: Durable creation outcome or reconciliation required
    API-->>Reviewer: Candidate execution status
```

The creation service validates the approved snapshot, expected digest and current supporting evidence. It coordinates competing execution requests with repository locks, records the creation claim before the external POST, and persists the verified native reference on success.

> [!WARNING]
> A timeout is not proof of failure: ServiceNow may have created a Problem before
> the response was lost. Reconciliation looks up the correlation identifier and
> verifies the matching Problem and payload. No match, ambiguity or unverified
> data does not authorize blindly issuing another create request.
> A correlation field is not a remote uniqueness constraint.

### Execution states

```mermaid
flowchart TD
    N["not_started"] -->|"Approved + preflight"| C["creating"]
    N -->|"Blocking preflight result"| B["blocked"]
    C -->|"Remote verification"| Created["created"]
    C -->|"Uncertain outcome"| R["reconciliation_required"]
    R -->|"Verified existing record"| Created
    R -->|"No unambiguous record"| R
    Created --> L["linking"]
    L -->|"All verified"| Done["completed"]
    L -->|"Incomplete / conflict"| F["partial_failure"]
    F -->|"Resume eligible linking"| L
    classDef work fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    classDef warn fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef success fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    class N,C,L work
    class B,R,F warn
    class Created,Done success
```

This is a conceptual recovery map of the persisted execution enum. The exact allowed transitions, failure handling and review state are implemented in [execution_service.py](../app/application/problem/execution_service.py), [problem_candidate.py](../app/infrastructure/database/repositories/problem_candidate.py) and [enums.py](../app/domain/problem/enums.py). Never manually force an uncertain candidate to not_started to make it execute again.

---

## Incident association and routing

### Checkpointed incident linking

After creation is verified, the executor associates the approved supporting
incidents with the native Problem. It verifies existing links before writing,
preserves incidents linked elsewhere, verifies successful associations and
persists progress. Partial completion can resume eligible association work
without another Problem creation.

```mermaid
flowchart TD
    P["Verified native Problem"] --> Read["Read approved supporting incident"]
    Read --> L{"Current Problem link"}
    L -->|"Already points to target"| Done["Verify association and checkpoint"]
    L -->|"Unassigned and eligible"| Patch["Attempt link and read back"]
    L -->|"Other Problem or invalid evidence"| Keep["Preserve existing state; report incomplete"]
    Patch --> V{"Verified target link?"}
    V -->|"Yes"| Done
    V -->|"No"| Keep
    Done --> Next{"More supporting incidents?"}
    Next -->|"Yes"| Read
    Next -->|"No"| Finish["Evaluate completion from checkpoints"]

    classDef entry fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    classDef decision fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef complete fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    classDef review fill:#FEE2E2,stroke:#DC2626,color:#7F1D1D,stroke-width:2px
    class P,Read,Patch entry
    class L,V,Next decision
    class Done,Finish complete
    class Keep review
```

The diagram describes per-incident handling, not a fixed ordering or a guarantee
that every incident in a candidate will be linked.

### Cause-based routing

```mermaid
flowchart TD
    P["Verified native Problem and linked incidents"] --> T{"Existing group?"}
    T -->|Yes| A["already_assigned<br/>Preserve ownership"]
    T -->|No| State{"New and no independent assignee?"}
    State -->|No| Review["review_required"]
    State -->|Yes| Predict["Classify documented root cause"]
    Predict --> Group["Resolve verified group"]
    Group -->|"Valid group"| Member{"Exactly one eligible member?"}
    Group -->|"Invalid or unresolved"| Review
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
    classDef entry fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    classDef decision fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef done fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    class P,Predict,Group,Both,Only,Severity,Patch entry
    class T,State,Member,Check,Verify,Review decision
    class Success,A done
```

Routing uses the documented cause, not the most common historical assignment group. It validates Problem identity (sys_id, number, correlation), scope and supporting incidents. It preserves an existing group and independently selected agent or Problem already in investigation. It fills category only when empty and only using a valid native Problem category.

For initial severity, it validates linked evidence and selects the strongest supporting incident by ascending numeric priority, then impact and urgency, with sys_id as a tie-breaker. It copies the impact/urgency pair from that incident only when the current pair is the default 3/3. Native ServiceNow calculates priority. It does not combine impact and urgency independently from unrelated incident rows.

The service re-reads the target before PATCH and verifies the result afterward, even when the update response is uncertain. This reduces overwrites and ambiguous outcomes; it is not a fully atomic cross-system compare-and-swap.

Assignment results are separate from creation/link completion. If no individual
qualifies, the verified group can still be assigned; a successful group route does
not imply an individual was assigned.

| Condition | Safe behavior |
| --- | --- |
| Existing assignment group | Preserve ownership and report already assigned |
| Problem not new or independently assigned | Require review; do not overwrite |
| Invalid or unsupported classification | Do not write invalid values |
| Group resolution fails | Do not route against an unverified group |
| No valid unique member | Group-only routing where group validation succeeds |
| Supporting evidence or target changed | Stop the update and require review |
| Uncertain PATCH response | Verify current record before reporting success |

**Code:** [incident link service](../app/infrastructure/servicenow/incident_link_service.py), [Problem routing service](../app/application/problem/routing_service.py).

---

## Native Problem lifecycle

```mermaid
flowchart LR
    N["New<br/>101"] --> A["Assess<br/>102"]
    A --> R["Root Cause Analysis<br/>103"]
    R --> F["Fix in Progress<br/>104"]
    F --> S["Resolved<br/>106"]
    S --> C["Closed<br/>107"]
    classDef init fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    classDef human fill:#F3E8FF,stroke:#9333EA,color:#581C87,stroke-width:2px
    classDef done fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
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

### Native ServiceNow evidence

<p align="center">
  <a href="assets/screenshots/problem-assignment.webp">
    <img src="assets/screenshots/problem-assignment.webp" alt="Native Problem PRB0040003 assigned to Network Support with Closed state" width="900">
  </a>
</p>

<p align="center"><sub>Figure 4 · Native Problem assignment to Network Support, severity and Closed state.</sub></p>

<details>
<summary><strong>View documented RCA, linked incidents and completed lifecycle</strong></summary>

<p align="center">
  <a href="assets/screenshots/problem-rca.webp">
    <img src="assets/screenshots/problem-rca.webp" alt="Problem root cause analysis evidence in ServiceNow" width="900">
  </a>
</p>

<p align="center"><sub>Figure 5 · Documented cause notes, incident evidence and workaround.</sub></p>

<p align="center">
  <a href="assets/screenshots/problem-linked-incidents.webp">
    <img src="assets/screenshots/problem-linked-incidents.webp" alt="Five historical incidents associated with PRB0040003" width="900">
  </a>
</p>

<p align="center"><sub>Figure 6 · Supporting incident associations.</sub></p>

<p align="center">
  <a href="assets/screenshots/problem-lifecycle.webp">
    <img src="assets/screenshots/problem-lifecycle.webp" alt="Native Problem activity history recording human review and lifecycle transitions" width="900">
  </a>
</p>

<p align="center"><sub>Figure 7 · Activity history documenting human review and the simulated closure.</sub></p>

<p align="center">
  <a href="assets/screenshots/problem-resolution.webp"><img src="assets/screenshots/problem-resolution.webp" alt="Proposed fix notes and PDI simulation boundary" width="730"></a><br><sub>Proposed fix notes and PDI simulation boundary</sub>
</p>

<p align="center">
  <a href="assets/screenshots/problem-audit.webp"><img src="assets/screenshots/problem-audit.webp" alt="Native confirmation, fix and completion audit information" width="730"></a><br><sub>Native confirmation, fix and completion audit information</sub>
</p>

</details>

> [!IMPORTANT]
> The record and work notes explicitly described a PDI simulation. There was no
> real infrastructure deployment, DNS change or independent technical validation
> of a fix. The native resolution code records the simulated workflow outcome;
> it must not be interpreted as proof that the proposed DNS remediation was applied.

---

## Operational analytics

The companion ServiceNow application provides access-request dashboards, review and operational analytics using recorded workflow state. The analytics design includes a configurable date filter; median and P95 decision time; callback/provisioning failure rates; oldest pending request; lifecycle funnel conversions; reliability by step; and time trends.

### Metrics and interpretation

| Metric | What it describes |
| --- | --- |
| Median decision time | Typical duration of completed approval decisions |
| P95 decision time | 95th-percentile decision latency within the eligible sample |
| Callback failure rate | Failed callbacks relative to completed callback outcomes |
| Provisioning failure rate | Failed provisioning relative to completed provisioning outcomes |
| Oldest pending request | Age of the oldest outstanding request in scope |
| Lifecycle progression | Counts and conversion between recorded stages |
| Workflow reliability | Success rates calculated from recorded workflow status outcomes |
| Performance trends | Time-series observations across the selected date range |

These metrics observe access request workflows, not AI model accuracy. They
should be derived from actual eligible records in the selected time window.
Definitions, denominator and handling of pending or incomplete states must be
consistent. No observed failures in a selected sample do not imply universal
100% reliability. A day with no completed decisions should not be interpreted
as evidence of instantaneous processing.

### PDI analytics walkthrough

<p align="center">
  <a href="assets/screenshots/approval-analytics.webp">
    <img src="assets/screenshots/approval-analytics.webp" alt="Approval and Provisioning Analytics showing date filters and operational performance metrics" width="900">
  </a>
</p>

<p align="center"><sub>Figure 8 · Operational performance for the selected 90-day PDI period.</sub></p>

<details>
<summary><strong>View performance trends and workflow reliability</strong></summary>

<p align="center">
  <a href="assets/screenshots/approval-performance-trends.webp">
    <img src="assets/screenshots/approval-performance-trends.webp" alt="Historical decision-time trend with period average and peak" width="900">
  </a>
</p>

<p align="center"><sub>Figure 9 · Performance trends across the selected date range.</sub></p>

<p align="center">
  <a href="assets/screenshots/approval-workflow-reliability.webp">
    <img src="assets/screenshots/approval-workflow-reliability.webp" alt="Request lifecycle conversion and reliability by recorded workflow stage" width="900">
  </a>
</p>

<p align="center"><sub>Figure 10 · Request lifecycle progression and workflow reliability.</sub></p>

</details>

These example screens display development-instance records captured on
December 24, 2026. The dashboard and selected-period analytics need not have
identical populations or denominators. Stage drop-off may reflect a rejected
or incomplete request rather than an infrastructure failure.

The native ServiceNow dashboard runs within the ServiceNow companion application.
See the [companion installation preview](https://github.com/ANSH-TAANK/servicenow-ai-platform/releases/tag/servicenow-preview-2026-12-31)
for the update set, installation instructions and demonstration data.
The repository also includes a separate [local ITSM workspace](../frontend/README.md)
for interacting with the FastAPI backend.

---

## Workflow validation checklist

| Workflow | Evidence to verify |
| --- | --- |
| Identity and access | Verified email, eligible identity, correct ServiceNow mapping and access gate |
| Manual approval | Decision, provisioning and authenticated callback states are independently visible; verify reachable HTTPS ingress (ngrok if needed) and the corresponding post-commit email attempt |
| Incident creation | Native number, mapped caller, valid group and classification |
| Notification and resolution | Native task state, event persistence and applicable delivery outcome |
| Read-only analysis | Correct source/state/time eligibility and no native writes |
| Candidate governance | Exact snapshot, independent reviewer and duplicate confirmation when required |
| Creation and recovery | Verified correlation, native Problem identity and persisted execution outcome |
| Linking and routing | Verified incident links, preserved existing ownership and read-back of updates |
| Native Problem lifecycle | Work notes, documented RCA and native progression; distinguish simulation from a verified fix |

For regression and PDI testing evidence, continue to [Testing](TESTING.md).
For the request contracts behind each step, continue to [API Reference](API_REFERENCE.md).

---

<p align="center">
  <a href="ARCHITECTURE.md"><img src="https://img.shields.io/badge/Previous%3A%20Architecture-475569?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik0yMCAxMkg1IE0xMSA2bC02IDYgNiA2Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="28" alt="Previous: Architecture"></a>
  &nbsp;
  <a href="../README.md"><img src="https://img.shields.io/badge/Home-475569?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Im0zIDEwIDktNyA5IDcgTTUgOXYxMmgxNFY5IE0xMCAyMXYtN2g0djciLz48L3N2Zz4%3D&amp;logoColor=white" height="28" alt="Home"></a>
  &nbsp;
  <a href="API_REFERENCE.md"><img src="https://img.shields.io/badge/Next%3A%20API%20Reference-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik00IDEyaDE1IE0xMyA2bDYgNi02IDYiLz48L3N2Zz4%3D&amp;logoColor=white" height="28" alt="Next: API Reference"></a>
</p>

# 04 · API Reference

[![Previous](https://img.shields.io/badge/Previous-Workflows-475569?style=for-the-badge)](WORKFLOWS.md)
[![Home](https://img.shields.io/badge/README-475569?style=for-the-badge&logo=github)](../README.md)
[![Next](https://img.shields.io/badge/Next-AI_Evaluation-2563EB?style=for-the-badge)](AI_EVALUATION.md)

> The HTTP API is versioned under `/api/v1`. Use the running application's OpenAPI specification as the authoritative contract for all current routes, fields, status codes and validation limits. Examples below document the verified workflows and omit secrets.

## Contents

- [API conventions](#api-conventions)
- [Discover the complete endpoint inventory](#discover-the-complete-endpoint-inventory)
- [Identity and access](#identity-and-access)
- [Incident APIs](#incident-apis)
- [Problem Management APIs](#problem-management-apis)
- [Error and state handling](#error-and-state-handling)
- [ServiceNow adapter contracts](#servicenow-adapter-contracts)
- [Example authorized test sequence](#example-authorized-test-sequence)

## API conventions

| Setting | Value |
| --- | --- |
| Local base URL | http://127.0.0.1:8000 |
| Default API prefix | /api/v1 |
| API docs | /docs |
| ReDoc | /redoc |
| Schema | /openapi.json |
| Protected requests | Authorization: Bearer &lt;access_token&gt; |
| Standard application request | application/json |
| Token endpoint | application/x-www-form-urlencoded |

Examples show a development hostname. Never publish actual authentication headers, OTPs, credentials, internal instance identifiers or user records.

```mermaid
flowchart LR
    Client["Client"] --> Token["JWT authentication"]
    Token --> Gate["Operation-specific<br/>authorization"]
    Gate --> Schema["Pydantic validation"]
    Schema --> Use["Application use case"]
    Use --> Result["Typed result"]
    Use --> Error["Mapped error"]
    classDef api fill:#DBEAFE,stroke:#2563EB,color:#172554
    classDef policy fill:#FEF3C7,stroke:#D97706,color:#78350F
    classDef ok fill:#DCFCE7,stroke:#16A34A,color:#14532D
    classDef bad fill:#FEE2E2,stroke:#DC2626,color:#7F1D1D
    class Client,Schema,Use api
    class Token,Gate policy
    class Result ok
    class Error bad
```

This diagram presents logical checks, not a promised exact FastAPI dependency/validation execution order.

## Discover the complete endpoint inventory

Source modules under [app/api/v1/endpoints](../app/api/v1/endpoints/) contain the route definitions; [router.py](../app/api/v1/router.py) assembles them. The existing README establishes these route groups:

| Endpoint group | Source |
| --- | --- |
| /api/v1/auth | [auth.py](../app/api/v1/endpoints/auth.py) |
| /api/v1/approval | [approval.py](../app/api/v1/endpoints/approval.py) |
| /api/v1/identity | [identity.py](../app/api/v1/endpoints/identity.py) |
| /api/v1/verification | [verification.py](../app/api/v1/endpoints/verification.py) |
| /api/v1/ai | [ai.py](../app/api/v1/endpoints/ai.py) |
| /api/v1/incidents | [incident.py](../app/api/v1/endpoints/incident.py) |
| /api/v1/problems | [problem.py](../app/api/v1/endpoints/problem.py) |
| /api/v1/health | [health.py](../app/api/v1/endpoints/health.py) |
| /api/v1/system | [system.py](../app/api/v1/endpoints/system.py) |
| Incident resolution callbacks | [resolution.py](../app/api/v1/endpoints/resolution.py) |

For the complete exact endpoint inventory (including account management, token refresh, callbacks, health and resolution routes), start the backend and run:

```powershell
$spec = Invoke-RestMethod http://127.0.0.1:8000/openapi.json
$spec.paths.PSObject.Properties | ForEach-Object {
    $path = $_.Name
    $_.Value.PSObject.Properties | Where-Object {
        $_.Name -in @("get","post","put","patch","delete","head","options")
    } | ForEach-Object {
        [PSCustomObject]@{
            Method = $_.Name.ToUpper()
            Path = $path
            Summary = $_.Value.summary
        }
    }
} | Format-Table -AutoSize
```

To save the generated contract locally:

```powershell
Invoke-WebRequest http://127.0.0.1:8000/openapi.json -OutFile openapi.local.json
```

This avoids inventing paths or payloads for modules whose latest full endpoint definitions were not supplied for this documentation. Inspect the live schema and apply actual callback security, not guessed request headers.

## Identity and access

### Register

```http
POST /api/v1/auth/register
Content-Type: application/json
```

```json
{
  "full_name": "Example User",
  "username": "example_user",
  "email": "user@example.com",
  "password": "<choose-a-valid-local-test-password>"
}
```

Creates a platform account, initiates verification and email delivery. Use a controlled development email destination.

### Verify email

```http
POST /api/v1/auth/verify-email
Content-Type: application/json
```

```json
{
  "email": "user@example.com",
  "verification_code": "<received-code>"
}
```

A valid code verifies email; the identity workflow can then link an existing eligible ServiceNow user or indicate that an access request is needed.

### Request enterprise access

```http
POST /api/v1/auth/access-request
Content-Type: application/json
```

```json
{
  "email": "user@example.com",
  "justification": "I need access to the approved development service desk."
}
```

Used when enterprise access has not already been granted. Do not create duplicate pending requests. Complete the configured native approval and provisioning workflow.

### Obtain token

```http
POST /api/v1/auth/token
Content-Type: application/x-www-form-urlencoded

username=example_user&password=<url-encoded-password>
```

Use the returned access token according to the current schema. Swagger provides a convenient authorized local way to test login. Keep refresh tokens and access tokens private. Use the actual current schema to determine accepted identifier and token refresh fields.

## Incident APIs

### Create incident

```http
POST /api/v1/incidents
Authorization: Bearer <access_token>
Content-Type: application/json
```

```json
{
  "issue": "Inventory synchronization requests are timing out after an endpoint migration."
}
```

| Field | Purpose |
| --- | --- |
| issue | Natural-language technical issue; validated by the request schema |

The application maps the authenticated user's ServiceNow caller reference, obtains a structured AI prediction, resolves a valid assignment group and optionally an eligible assignee, then creates the native record.

The current response uses the incident application/API schemas. It includes the created incident information and normalized classification/routing details. Inspect the actual response model; do not construct a fake native incident number or assume a provider recommendation is the actual persisted value.

### Incident resolution and callbacks

Use the exact configured routes and schemas in the [resolution endpoint](../app/api/v1/endpoints/resolution.py) and [approval endpoint](../app/api/v1/endpoints/approval.py). The webhook key and associated authorization dependency are distinct from the platform bearer token. Resending a callback should be handled according to the event/recovery contract, not by initiating another unrelated incident creation.

## Problem Management APIs

### Route matrix

Base path: `/api/v1/problems`.

| Method | Path | Authorized operation | Side effects |
| --- | --- | --- | --- |
| POST | /analyze | Run historical analysis under configured analysis access | ServiceNow reads, optional AI processing; no candidate registration or native write |
| POST | /candidates/submit | Register evidence-backed candidates | PostgreSQL candidate state |
| GET | /candidates/pending | List pending reviewer queue | Read platform data |
| GET | /candidates/{candidate_id} | View authorized candidate | Read platform data |
| POST | /candidates/{candidate_id}/approve | Distinct reviewer approval | PostgreSQL review state |
| POST | /candidates/{candidate_id}/reject | Distinct reviewer rejection | PostgreSQL review state |
| POST | /candidates/{candidate_id}/execute | Execute approved snapshot or resume supported work | Native creation/link/routing, plus durable platform state |
| POST | /candidates/{candidate_id}/reconcile | Locate and verify an uncertain existing Problem | Native read, possible platform execution-state recovery |

All Problem operations require configured instance and user authorization. Pending review list is reviewer-scoped; candidate details enforce reader scope and ownership rules.

```mermaid
sequenceDiagram
    autonumber
    actor S as Submitter
    actor R as Reviewer
    participant API as Problem endpoints
    participant DB as PostgreSQL
    participant SN as ServiceNow
    S->>API: POST /analyze
    API->>SN: Read historical records
    API-->>S: Patterns and RCA
    S->>API: POST /candidates/submit
    API->>DB: Register snapshot
    API-->>S: candidate_id + snapshot_digest
    R->>API: GET /candidates/pending
    R->>API: GET /candidates/{id}
    API-->>R: Evidence, snapshot, duplicate comparisons
    R->>API: POST /candidates/{id}/approve
    API->>DB: Persist review of exact digest
    R->>API: POST /candidates/{id}/execute
    API->>SN: Revalidate, create/recover, link, route
    API->>DB: Persist execution progress
    API-->>R: Verified outcome
```

### 1. Analyze historical incidents

```http
POST /api/v1/problems/analyze
Authorization: Bearer <submitter_access_token>
Content-Type: application/json
```

```json
{
  "lookback_days": 90,
  "minimum_incidents": 5,
  "batch_size": 100
}
```

| Request field | Type | Default | Validation |
| --- | --- | --- | --- |
| lookback_days | integer | 90 | 1–3650 |
| minimum_incidents | integer | 5 | at least 5 |
| batch_size | integer | 100 | 1–1000 |

Response top-level fields:

| Field | Meaning |
| --- | --- |
| incidents_analyzed | Number of historical incidents included |
| recurring_patterns_found | Detected patterns |
| problems_created | Zero for dry run |
| problems_identified | Candidate descriptions and supporting incident identifiers |
| analyses | RCA status/outcome, cause, notes, workaround, recommended fix, confidence and evidence ids |
| dry_run | Read-only analysis indicator |
| message | Additional information if supplied |

A dry run identifying zero patterns is a valid result, not necessarily an error.

### 2. Submit candidates

```http
POST /api/v1/problems/candidates/submit
Authorization: Bearer <submitter_access_token>
Content-Type: application/json
```

```json
{
  "lookback_days": 90,
  "minimum_incidents": 5,
  "batch_size": 100
}
```

Uses the same analysis parameters, with unknown fields forbidden by the submission request schema. The service runs analysis and registers validated snapshots; it does not accept arbitrary client-built Problem text as authorization to create a native task.

The response reports `incidents_analyzed`, `recurring_patterns_found`, `candidates`, `created_count`, `already_registered_count`, `skipped_count` and `snapshot_failures`. Here `created_count` refers to platform candidate registrations, not native Problem creation.

From a candidate, save the returned `candidate_id` and `snapshot_digest`. Never substitute a random digest.

### 3. Review queue and candidate details

```http
GET /api/v1/problems/candidates/pending?limit=100&offset=0
Authorization: Bearer <reviewer_access_token>
```

`limit` defaults to 100 and accepts 1–100. `offset` defaults to zero and must be non-negative.

```http
GET /api/v1/problems/candidates/<candidate_id>
Authorization: Bearer <authorized_access_token>
```

The candidate view contains the instance, submitter, review state, execution state, snapshot, digest, timestamps, review information and optional native Problem reference.

The snapshot comprises validated description, RCA and evidence attributes:

| Group | Fields |
| --- | --- |
| Descriptive | short_description, description |
| RCA | root_cause, cause_notes, confidence, workaround, fix_recommendation |
| Evidence | supporting_incident_sys_ids, minimum_incidents, evidence_fingerprint |
| References | category, business_service, configuration_item (optional) |
| Duplicate review | duplicate_review, including existing_problems_fingerprint and residual comparisons if present |

A native sys_id/number may remain absent until creation is independently verified.

### 4. Approve an exact snapshot

```http
POST /api/v1/problems/candidates/<candidate_id>/approve
Authorization: Bearer <reviewer_access_token>
Content-Type: application/json
```

```json
{
  "expected_snapshot_digest": "<actual-64-character-lowercase-hex-digest>",
  "review_notes": "Reviewed supporting incident evidence and the documented root cause.",
  "duplicate_review_confirmed": false
}
```

| Field | Contract |
| --- | --- |
| expected_snapshot_digest | Required; 64 lowercase hexadecimal characters |
| review_notes | Required; trimmed and 1–500 characters |
| duplicate_review_confirmed | Strict boolean; defaults false; required confirmation for residual duplicate review |

For a snapshot containing duplicate review, set confirmation to true **only after actually reviewing the comparisons** and concluding they do not block execution. Do not blanket-confirm unknown comparisons.

A reviewer cannot approve their own submission even if they have both permissions.

### 5. Reject a candidate

```http
POST /api/v1/problems/candidates/<candidate_id>/reject
Authorization: Bearer <reviewer_access_token>
Content-Type: application/json
```

```json
{
  "expected_snapshot_digest": "<actual-snapshot-digest>",
  "review_notes": "Supporting evidence does not justify a distinct Problem."
}
```

Uses the review request schema. A rejected candidate must not proceed to native Problem creation.

### 6. Execute approved candidate

```http
POST /api/v1/problems/candidates/<candidate_id>/execute
Authorization: Bearer <reviewer_access_token>
Content-Type: application/json
```

```json
{
  "expected_snapshot_digest": "<actual-approved-snapshot-digest>"
}
```

Execution revalidates the approved candidate and evidence, creates or recovers the native Problem, associates supporting incidents, and produces a routing result when the configured workflow reaches routing.

The following example is redacted from the successful PDI outcome; replace placeholders with actual returned identifiers before calling any endpoint.

```json
{
  "candidate_id": "<candidate-uuid>",
  "snapshot_digest": "<sha256-snapshot-digest>",
  "review_status": "approved",
  "execution_status": "completed",
  "servicenow_sys_id": "<native-problem-sys-id>",
  "servicenow_number": "PRB0040003",
  "supporting_incidents_count": 5,
  "linked_incidents_count": 5,
  "execution_error": null,
  "routing": {
    "status": "assigned",
    "assignment_group_sys_id": "<verified-group-sys-id>",
    "assigned_to_sys_id": "<verified-user-sys-id>",
    "category": "network",
    "impact": "2",
    "urgency": "2",
    "priority": "3",
    "error": null
  }
}
```

A repeated successful execution returned the same native Problem and `routing.status = "already_assigned"`. Creation/link completion is not the native Problem's resolution or closure. Routing can be null or require separate review; also inspect the individual assignee field rather than assuming a human was selected.

### 7. Reconcile an uncertain create

```http
POST /api/v1/problems/candidates/<candidate_id>/reconcile
Authorization: Bearer <reviewer_access_token>
Content-Type: application/json
```

```json
{
  "expected_snapshot_digest": "<actual-approved-snapshot-digest>"
}
```

The service locates and verifies the existing native Problem by stored correlation and payload. This operation does not create another native Problem. If a verified reference is recovered, the normal execution/linking path can continue as allowed by state. An empty or ambiguous correlation lookup is not permission to issue another create.

## Error and state handling

| Class | Meaning / response behavior |
| --- | --- |
| Authentication error | Missing/invalid/expired token; acquire an authorized token |
| 403 | Problem access policy denies operation, including self-review or unauthorized instance/role |
| 404 | Candidate not found within the permitted context |
| 409 | Candidate conflict or integrity failure, such as incompatible state or snapshot |
| 422 | Request schema validation failure for invalid input |
| 500 | Unexpected candidate operation or analysis failure; investigate safe logs |

The Problem endpoint maps application access, lookup, integrity and conflict exceptions to HTTP outcomes. Execution also returns persisted business statuses; an HTTP success response does not prove all remote steps completed. Always inspect the response and native evidence.

| Review status | Interpretation |
| --- | --- |
| pending | Awaiting decision |
| approved | Review accepted exact candidate snapshot |
| rejected | Review rejected |
| stale | Candidate evidence is no longer suitable for that review |

| Execution status | Interpretation |
| --- | --- |
| not_started | No creation attempt authorized/claimed yet |
| blocked | Execution blocked by a state/evidence guard |
| creating | Creation has been claimed; remote outcome may need recovery |
| created | Native record identity verified |
| linking | Incident association work in progress |
| completed | Creation and linking completed |
| partial_failure | Some linking work incomplete |
| reconciliation_required | Uncertain native creation must be investigated |

Routing status is separately returned. Verified assignment yields assigned; existing group yields already_assigned; a changed/ineligible/unverified target can yield review_required. Inspect `routing.error` and documented state before retrying. Do not manually clear review or execution state to bypass safeguards.

## ServiceNow adapter contracts

Selected integration paths verified in the project:

| Method | Path | Purpose |
| --- | --- | --- |
| POST | /api/now/table/incident | Create native incident |
| GET | /api/now/table/incident | Historical/evidence lookup |
| GET/POST | /api/now/table/problem | Read existing Problems, create controlled Problem |
| GET/PATCH | /api/now/table/problem/{sys_id} | Verify and update native Problem |
| GET | /api/now/table/sys_user_grmember | Inspect group membership |
| GET | /api/now/table/sys_user/{sys_id} | Verify active assignment user |
| GET | /api/now/table/sys_choice | Validate native category choices |
| POST | /api/x_2108899_servic_0/incident_assignment_routing/resolve | Scoped routing resolver |

The scoped resource path is deployment-specific, defined in [endpoints.py](../app/infrastructure/servicenow/endpoints.py). The backend also uses configured identity/approval integration operations. Directly invoking remote writes bypasses platform controls; follow authorized application workflows when testing.

Resolver request body:

```json
{
  "assignment_group": "Network Support",
  "category": "network",
  "subcategory": "dns"
}
```

The assignment service checks success/resolved flags, validates a group with a 32-character sys_id and a name, then uses verified reference values. It queries group membership conservatively and checks the sole user's active status before direct assignment.

## Example authorized test sequence

Using Swagger, work with two distinct platform accounts and their authorized local PDI.

1. Register, verify and map both accounts. Confirm their submitter/reviewer authorization in the local configuration.
2. Submitter: analyze and inspect the evidence.
3. Submitter: submit, capture returned candidate UUID and actual digest.
4. Reviewer: view the pending candidate, read RCA, evidence and residual comparisons.
5. Reviewer: approve using exact digest and genuine notes.
6. Reviewer: execute. Confirm native number, correlation, linked count and routing result.
7. Reviewer: repeat the same approved execute request and verify no extra Problem is created.
8. If creation is uncertain, use reconcile and read native records; never manufacture a success status.
9. In ServiceNow, verify assignment, notifications and native state independently of API status.

---

[![Previous](https://img.shields.io/badge/Previous-Workflows-475569?style=for-the-badge)](WORKFLOWS.md)
[![Home](https://img.shields.io/badge/README-475569?style=for-the-badge&logo=github)](../README.md)
[![Next](https://img.shields.io/badge/Next-AI_Evaluation-2563EB?style=for-the-badge)](AI_EVALUATION.md)

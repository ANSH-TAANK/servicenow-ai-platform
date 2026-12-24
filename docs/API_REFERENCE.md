# 04 · API Reference

<p align="center">
  <a href="WORKFLOWS.md"><img src="https://img.shields.io/badge/Previous%3A%20Workflows-475569?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik0yMCAxMkg1IE0xMSA2bC02IDYgNiA2Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="28" alt="Previous: Workflows"></a>
  &nbsp;
  <a href="../README.md"><img src="https://img.shields.io/badge/Home-475569?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Im0zIDEwIDktNyA5IDcgTTUgOXYxMmgxNFY5IE0xMCAyMXYtN2g0djciLz48L3N2Zz4%3D&amp;logoColor=white" height="28" alt="Home"></a>
  &nbsp;
  <a href="AI_EVALUATION.md"><img src="https://img.shields.io/badge/Next%3A%20AI%20Evaluation-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik00IDEyaDE1IE0xMyA2bDYgNi02IDYiLz48L3N2Zz4%3D&amp;logoColor=white" height="28" alt="Next: AI Evaluation"></a>
</p>

The REST API is organized under the default versioned prefix `/api/v1`.
The reference covers identity, enterprise access, incident intake, and the
governed Problem Management operations.

> [!IMPORTANT]
> The running application's OpenAPI specification is the authoritative contract
> for the installed revision. The Problem request limits, candidate schemas and
> routing result fields below were cross-checked against the available source
> excerpts. Identity and incident examples are based on the documented project
> workflows; confirm the latest schemas for those operations in Swagger.
> Examples omit secrets and use placeholders or explicitly illustrative values.

## Contents

<p align="left">
  <a href="#api-conventions"><img src="https://img.shields.io/badge/API%20conventions-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Im04IDYtNiA2IDYgNiBtOC0xMiA2IDYtNiA2IE0xNCA0bC00IDE2Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="24" alt="API conventions"></a>
  &nbsp;
  <a href="#discover-the-complete-endpoint-inventory"><img src="https://img.shields.io/badge/Endpoint%20inventory-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxyZWN0IHg9IjQiIHk9IjQiIHdpZHRoPSIxNiIgaGVpZ2h0PSIxNiIgcng9IjIiLz48cGF0aCBkPSJNOCA5aDggTTggMTNoOCBNOCAxN2g1Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="24" alt="Endpoint inventory"></a>
  &nbsp;
  <a href="#identity-and-access"><img src="https://img.shields.io/badge/Identity%20and%20access-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik0xMiAyIDMgNnY2YzAgNSA0IDggOSAxMCA1LTIgOS01IDktMTBWNnogTTggMTJsMyAzIDUtNiIvPjwvc3ZnPg%3D%3D&amp;logoColor=white" height="24" alt="Identity and access"></a>
</p>

<p align="left">
  <a href="#incident-apis"><img src="https://img.shields.io/badge/Incident%20APIs-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxyZWN0IHg9IjQiIHk9IjMiIHdpZHRoPSIxNiIgaGVpZ2h0PSIxOCIgcng9IjIiLz48cGF0aCBkPSJNMTIgN3Y2IE0xMiAxN2guMDEiLz48L3N2Zz4%3D&amp;logoColor=white" height="24" alt="Incident APIs"></a>
  &nbsp;
  <a href="#problem-management-apis"><img src="https://img.shields.io/badge/Problem%20Management%20APIs-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxyZWN0IHg9IjQiIHk9IjMiIHdpZHRoPSIxNiIgaGVpZ2h0PSIxOCIgcng9IjIiLz48cGF0aCBkPSJNOCA4aDggTTggMTJoNSBNOCAxNmwyIDIgNC00Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="24" alt="Problem Management APIs"></a>
  &nbsp;
  <a href="#error-and-state-handling"><img src="https://img.shields.io/badge/Error%20and%20state%20handling-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Im0xMiAzIDEwIDE4SDJ6IE0xMiAxMHY0IE0xMiAxN2guMDEiLz48L3N2Zz4%3D&amp;logoColor=white" height="24" alt="Error and state handling"></a>
</p>

<p align="left">
  <a href="#servicenow-adapter-contracts"><img src="https://img.shields.io/badge/ServiceNow%20adapter%20contracts-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxyZWN0IHg9IjMiIHk9IjQiIHdpZHRoPSIxOCIgaGVpZ2h0PSI3IiByeD0iMiIvPjxyZWN0IHg9IjMiIHk9IjEzIiB3aWR0aD0iMTgiIGhlaWdodD0iNyIgcng9IjIiLz48cGF0aCBkPSJNNyA3LjVoLjAxIE03IDE2LjVoLjAxIE0xMSA3LjVoNiBNMTEgMTYuNWg2Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="24" alt="ServiceNow adapter contracts"></a>
  &nbsp;
  <a href="#example-authorized-test-sequence"><img src="https://img.shields.io/badge/Authorized%20test%20sequence-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxjaXJjbGUgY3g9IjEyIiBjeT0iMTIiIHI9IjkiLz48cGF0aCBkPSJtOCAxMiAzIDMgNS02Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="24" alt="Authorized test sequence"></a>
</p>

---

## API conventions

| Setting | Value |
| --- | --- |
| Local base URL | `http://127.0.0.1:8000` |
| Default API prefix | `/api/v1` |
| Interactive API docs | [Swagger UI](http://127.0.0.1:8000/docs) |
| Reference documentation | [ReDoc](http://127.0.0.1:8000/redoc) |
| Machine-readable contract | [OpenAPI JSON](http://127.0.0.1:8000/openapi.json) |
| Authentication scheme | OAuth2 password-form token endpoint; JWT Bearer access token |
| Protected requests | `Authorization: Bearer <access_token>` |
| Standard application request | `application/json` |
| Documented token endpoint | `application/x-www-form-urlencoded` |

Examples show a development hostname. Never publish actual authentication
headers, OTPs, credentials, internal instance identifiers or user records.
Replace values enclosed in angle brackets before testing; they are not accepted
literal credentials or valid identifier values.

### Request and authorization boundary

| Credential or access context | Purpose |
| --- | --- |
| Platform access token | JWT extracted by FastAPI `OAuth2PasswordBearer`; validates signature, token type, persisted unrevoked session and active, verified, non-deleted account |
| Verified enterprise identity | Establishes eligibility for protected incident operations |
| Authorized Problem submitter | Permits historical analysis and candidate submission within the configured instance |
| Authorized Problem reviewer | Permits review and eligible execution/reconciliation, with separation of duties |
| Webhook authentication | Authenticates configured ServiceNow callbacks; independent of platform login tokens |
| ServiceNow integration credentials | Backend-to-ServiceNow communication; never sent by the application client |

A valid bearer token does not by itself satisfy enterprise approval or Problem
authorization. The API uses operation-specific checks; native ServiceNow roles
are distinct from platform submitter/reviewer allowlists.

```mermaid
flowchart LR
    Client["Protected request"] --> Token{"Valid JWT and active session?"}
    Token -->|"No"| Error["Mapped error"]
    Token -->|"Yes"| Gate{"Operation authorized?"}
    Gate -->|"No"| Error
    Gate -->|"Yes"| Schema{"Valid request?"}
    Schema -->|"No"| Error
    Schema -->|"Yes"| Use["Application use case"]
    Use --> Result["Typed result"]
    Use --> Error
    classDef api fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    classDef policy fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef ok fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    classDef bad fill:#FEE2E2,stroke:#DC2626,color:#7F1D1D,stroke-width:2px
    class Client,Use api
    class Token,Gate,Schema policy
    class Result ok
    class Error bad
```

This diagram presents logical checks for a protected route, not a promised
exact FastAPI dependency/validation execution order. HTTP success reports
request handling, not necessarily completion of all downstream operations.

### Read-only request example

With an explicitly authorized access token in your current PowerShell session,
the following inspects historical evidence without creating a native Problem.
Use the actual submitter token from your local authentication flow.

```powershell
$base = "http://127.0.0.1:8000/api/v1"
# Supply the real token locally; never paste it into committed docs.
$headers = @{ Authorization = "Bearer $accessToken" }
$body = @{
    lookback_days = 90
    minimum_incidents = 5
    batch_size = 100
} | ConvertTo-Json

Invoke-RestMethod -Method Post -Uri "$base/problems/analyze" `
    -Headers $headers -ContentType "application/json" -Body $body
```

Analysis may send approved incident evidence to a configured AI provider; it is
read-only with respect to ServiceNow records and candidate registration.

---

## Discover the complete endpoint inventory

Source modules under [app/api/v1/endpoints](../app/api/v1/endpoints/) contain
the route definitions; [router.py](../app/api/v1/router.py) assembles them.
The following table is a module-level map, not an assertion that each group
has a callable root endpoint.

| Endpoint group | Responsibility | Source |
| --- | --- | --- |
| `/api/v1/auth` | Registration, authentication and platform access | [auth.py](../app/api/v1/endpoints/auth.py) |
| `/api/v1/servicenow/callback` | Authenticated manual enterprise access decision callback; verify mounted route in OpenAPI | [approval.py](../app/api/v1/endpoints/approval.py) |
| `/api/v1/identity` | ServiceNow identity verification | [identity.py](../app/api/v1/endpoints/identity.py) |
| `/api/v1/incidents` | Protected incident operations | [incident.py](../app/api/v1/endpoints/incident.py) |
| `/api/v1/problems` | Analysis, snapshot review and controlled execution | [problem.py](../app/api/v1/endpoints/problem.py) |
| `/api/v1/health` | Health operations | [health.py](../app/api/v1/endpoints/health.py) |
| Incident resolution callbacks | Native resolution-event integration; confirm mounted path | [resolution.py](../app/api/v1/endpoints/resolution.py) |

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

### Inspect a particular operation and its response schemas

```powershell
$route = $spec.paths.PSObject.Properties["/api/v1/problems/analyze"].Value
$route.post | ConvertTo-Json -Depth 30

$spec.components.schemas.ProblemAnalysisRequestSchema |
    ConvertTo-Json -Depth 30
$spec.components.schemas.ProblemAnalysisResponseSchema |
    ConvertTo-Json -Depth 30
```

The path inspection includes request-body metadata, reference schemas, declared
responses and operation security when exposed by OpenAPI. Schema references
can be resolved through `components.schemas`.

For identity, refresh-token, verification, AI, native callback, health and system
operations, use the generated inventory and corresponding source file for exact
paths and payloads. Do not assume every custom dependency appears as a complete
security declaration in OpenAPI. Inspect the actual access-policy implementation
and configured callback authentication.

This avoids inventing endpoint contracts for modules whose latest complete
definitions were not supplied for this documentation.

---

## Identity and access

### Authentication and enterprise access sequence

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant API as Platform API
    participant DB as PostgreSQL
    participant SN as ServiceNow
    User->>API: Register account
    API->>DB: Persist account and verification state
    Note over User,API: Receive verification email through configured provider
    User->>API: Verify email
    API->>SN: Check eligible identity
    alt Existing eligible ServiceNow identity
        API->>DB: Link identity and approved access state
        User->>API: Authenticate verified platform account
        API-->>User: Issue session-bound tokens
    else Manual access required
        User->>API: Authenticate verified platform account
        API-->>User: Issue session-bound tokens
        User->>API: Submit own access justification with Bearer token
        API->>SN: Route enterprise approval request
        SN-->>API: Authenticated decision / provisioning callback
        API->>DB: Synchronize verified workflow state
    end
    Note over User,API: Protected ITSM actions also require enterprise eligibility
```

The sequence represents the documented access journey; it omits rejection and
failed-provisioning branches. Approval, verification and successful provisioning
are separate conditions. See [Workflows](WORKFLOWS.md) for the native approval UI.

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

A valid code verifies email; the identity workflow can then link an existing
eligible ServiceNow user or indicate that an access request is needed. Email
verification is not equivalent to enterprise authorization. The issued code expires in 10 minutes; five wrong attempts lock that code. Failures are recorded before returning an error. Use the resend endpoint when eligible.

```http
POST /api/v1/auth/resend-verification
Content-Type: application/json
```

```json
{
  "email": "user@example.com"
}
```

Resend has a 60-second cooldown and up to three resends per batch; a new batch becomes available after one hour without a resend. It rotates the code, resets the wrong-attempt counter and invalidates the old code. A generic eligibility response does not guarantee email delivery.

### Request enterprise access

```http
POST /api/v1/auth/access-request
Authorization: Bearer <access_token>
Content-Type: application/json
```

```json
{
  "email": "user@example.com",
  "justification": "I need access to the approved development service desk."
}
```

Used when enterprise access has not already been granted. Authenticate the verified platform account first; the request email must match that account. Missing bearer authentication is rejected with 401; mismatched account email is rejected with 403 (`ACCESS_REQUEST_IDENTITY_MISMATCH`). Complete the configured native approval and provisioning workflow; do not create duplicate pending requests.

### Obtain token

```http
POST /api/v1/auth/token
Content-Type: application/x-www-form-urlencoded

username=example_user&password=<url-encoded-password>
```

The platform declares `OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")` in
[auth dependencies](../app/api/dependencies/auth.py). The password-form token
endpoint issues platform JWT credentials; the Bearer dependency extracts the
access token and the authentication dependency validates its claims, persisted session and user state. This is not an external
OAuth identity provider or a claim about outbound ServiceNow authentication.

Use the returned access token according to the current schema. Swagger provides
a convenient authorized local way to test login. Keep refresh tokens and access
tokens private. Use the actual current schema to determine accepted identifier
and token refresh fields; the form body above represents the documented
username/password login example, not JSON.

### Refresh and logout

Both `POST /api/v1/auth/login` and the OAuth2 token endpoint issue an access token and refresh token tied to one PostgreSQL-backed session. A verified account can sign in before enterprise access has been granted; enterprise operations still enforce their own authorization.

```http
POST /api/v1/auth/refresh
Content-Type: application/json
```

```json
{
  "refresh_token": "<current-refresh-token>"
}
```

A successful response preserves the existing JSON fields `access_token`, `refresh_token` and `token_type` (Bearer). Replace both locally stored tokens after each successful refresh. The session ID (`sid`) remains the same, token IDs (`jti`) change, and the original session expiry is not extended. Previously issued access tokens can remain valid until expiry unless the session is revoked. Reuse of a valid, already rotated refresh token revokes the whole session family. Concurrent refresh calls from the same family must be serialized by the client; replay or an uncertain refresh response may require a fresh login.

```http
POST /api/v1/auth/logout
Authorization: Bearer <access_token>
```

```json
{
  "message": "Logged out successfully."
}
```

Logout revokes only that session. The same session's access and refresh tokens subsequently return 401 on protected and refresh requests. `GET /api/v1/auth/me` is a read-only way to verify current authentication. Existing tokens without a session ID are no longer accepted by protected API operations; sign in again after upgrading. Never publish real tokens.

### Rate limits

| Operation | Initial fixed-window limit |
| --- | --- |
| Registration | 5 / 15 minutes per IP |
| Login and OAuth2 token | 30 / 15 minutes per IP (shared) |
| Known account login | 5 failed attempts / 15 minutes across username and email; valid password attempts are refunded |
| Unknown login identifier | 5 / 15 minutes per normalized identifier |
| Refresh | 60 / 15 minutes per IP |
| Verify email | 30 / 10 minutes per IP, plus the per-code attempt cap |
| Resend verification | 10 / 15 minutes per IP, plus per-account cooldown and batch cap |
| Incident creation | 10 / minute per authenticated user |

HTTP rate-limit rejection returns 429, a `Retry-After` header and a response such as:

```json
{
  "success": false,
  "error": {
    "code": "RATE_LIMIT_EXCEEDED",
    "message": "Too many requests. Please try again later."
  },
  "retry_after": 60
}
```

The retry duration is calculated from the active bucket; the value above is illustrative. OTP-specific throttling has its own error codes. IP policies use the ASGI client address; configure trusted proxy handling for the deployment rather than accepting arbitrary forwarded headers.

### Verify a ServiceNow identity

```http
POST /api/v1/identity/verify
Authorization: Bearer <access_token>
```

The supplied identity endpoint source defines a protected operation without a
client-provided identity request body. The current authenticated platform user
is supplied to the identity service through the authentication dependency.
Use the live `VerifyIdentityResponse` schema for response fields.

### Manual enterprise access decision callback

The [approval endpoint](../app/api/v1/endpoints/approval.py) declares the
`/servicenow/callback` router path, mounted under the configured API version
prefix. It is protected by the existing webhook-auth dependency, not the
platform user's OAuth2 Bearer token. Confirm the full mounted route and
required authentication header in the running OpenAPI contract.

| Request field | Contract |
| --- | --- |
| `fastapi_user_id` | Platform user UUID |
| `action` | `approved` or `rejected` |
| `approval_request_number` | Nonempty native approval number |
| `servicenow_user_sys_id` | Required for an approved callback |
| `reason` | Optional rejection reason |

The service validates pending state under a row lock, updates the decision
and identity where applicable, then commits. Only after a successful commit
does it attempt the corresponding access-decision email. A repeated processed
callback is rejected without another email. Email-provider or rendering
failure is logged and does not change the successful callback outcome; a
success response is not proof of email delivery. No delivery retry queue is
implemented. See [ApprovalCallbackRequest](../app/application/approval/requests.py)
and [ApprovalService](../app/application/approval/service.py).

### Source references

| Responsibility | Implementation |
| --- | --- |
| Account operations | [Auth endpoint](../app/api/v1/endpoints/auth.py), [authentication service](../app/application/auth/service.py) |
| Sessions and abuse controls | [session service](../app/application/auth/session_service.py), [rate limit policy](../app/application/auth/rate_limit.py), [HTTP limit dependencies](../app/api/dependencies/rate_limit.py) |
| Identity verification | [Identity endpoint](../app/api/v1/endpoints/identity.py), [identity service](../app/application/identity/service.py) |
| Enterprise approval | [Approval endpoint](../app/api/v1/endpoints/approval.py), [approval service](../app/application/approval/service.py) |
| Protected access and callback authorization | [Auth dependencies](../app/api/dependencies/auth.py), [incident dependencies](../app/api/dependencies/incident.py), [webhook authentication](../app/api/dependencies/webhook_auth.py) |

---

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

The response uses the incident application/API schemas. It reports the created
incident information and normalized classification/routing details. Inspect the
actual response model and native record; a provider recommendation is not
necessarily the persisted value.

For illustration, the earlier project documentation used the following response
shape. Identifiers and classifications below are placeholders or sample values,
not a captured response from the current instance.

```json
{
  "success": true,
  "message": "Incident created successfully.",
  "incident": {
    "incident_number": "<returned-native-incident-number>",
    "short_description": "Inventory synchronization timeout",
    "description": "Inventory synchronization requests are timing out.",
    "category": "<returned-category>",
    "subcategory": "<returned-subcategory>",
    "assignment_group": "<returned-assignment-group>",
    "impact": "2",
    "urgency": "2"
  }
}
```

The documented creation workflow returned HTTP 201 in the development
demonstration. Use the live OpenAPI response definition for the current contract;
the illustrative object is not a complete guarantee of all fields.
Verify the native incident number, caller, classification, priority and routing
before claiming successful assignment.

**Code:** [incident endpoint](../app/api/v1/endpoints/incident.py),
[incident service](../app/application/incident/service.py),
[ServiceNow mapper](../app/application/incident/mappers/servicenow.py).

### Incident resolution and callbacks

Use the exact configured routes and schemas in the [resolution endpoint](../app/api/v1/endpoints/resolution.py)
and [approval endpoint](../app/api/v1/endpoints/approval.py). The webhook key
and associated authorization dependency are distinct from the platform bearer
token. Resending a callback should be handled according to the event/recovery
contract, not by initiating another unrelated incident creation.

Never use an invented callback header or payload. Inspect
[webhook authentication](../app/api/dependencies/webhook_auth.py) and
[resolution service](../app/application/incident/resolution_service.py) before
exercising callback routes. Native assignment and SLA notifications remain
ServiceNow-managed.

---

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

All Problem operations require configured instance and user authorization.
Analysis and submission require submitter access. Pending review is
reviewer-scoped; candidate details enforce reader scope and ownership rules.
Approval, rejection, execution and reconciliation require an authorized reviewer
distinct from the original submitter.

The path parameter `candidate_id` is the platform candidate UUID, not a
ServiceNow Problem number or sys_id. The `expected_snapshot_digest` is taken
from the actual candidate response. Use the same exact reviewed artifact
throughout the decision and execution flow.

| Operation | Response model / shape |
| --- | --- |
| Analyze | `ProblemAnalysisResponseSchema` |
| Submit | `ProblemCandidateSubmissionResponseSchema` |
| Pending queue | Array of `ProblemCandidateViewResponseSchema` |
| Candidate detail, approve, reject | `ProblemCandidateViewResponseSchema` |
| Execute, reconcile | `ProblemExecutionResponseSchema` |

The supplied route definitions declare 200 for analysis and submission and use
the standard successful response for queue, detail and review operations.
Check the live schema for execution/reconciliation status declarations and
additional response details.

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
    alt Reviewer approves
        R->>API: POST /candidates/{id}/approve
        API->>DB: Persist review of exact digest
        R->>API: POST /candidates/{id}/execute
        API->>SN: Revalidate, create/recover, link, route
        API->>DB: Persist execution progress
        API-->>R: Execution result
    else Reviewer rejects
        R->>API: POST /candidates/{id}/reject
        API->>DB: Persist rejection
        API-->>R: Rejected candidate
    end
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

Example of a valid dry run without a recurring pattern (illustrative values):

```json
{
  "problems_identified": [],
  "analyses": [],
  "incidents_analyzed": 5,
  "recurring_patterns_found": 0,
  "problems_created": 0,
  "dry_run": true,
  "message": null
}
```

A dry run identifying zero patterns is a valid result, not necessarily an
error. The `message` field is optional/nullable; the exact text, evidence and
outcome depend on the current analysis.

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

| Field | Type | Meaning |
| --- | --- | --- |
| `incidents_analyzed` | Integer | Historical incidents analyzed |
| `recurring_patterns_found` | Integer | Patterns found |
| `candidates` | Array | Authorized persisted candidate views |
| `created_count` | Integer | New local candidate registrations |
| `already_registered_count` | Integer | Candidates already registered |
| `skipped_count` | Integer | Candidates skipped |
| `snapshot_failures` | Integer | Snapshot preparation failures |

From a candidate, save the returned `candidate_id` and `snapshot_digest`.
Never substitute a random digest. Submission runs its own analysis; an earlier
dry-run result is not a write authorization or a guarantee of an identical
snapshot.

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

The pending route returns an array (which may be empty); candidate detail
returns a single authorized object.

| Candidate view field | Purpose |
| --- | --- |
| `candidate_id` | UUID of the persisted platform candidate |
| `instance_url` | Bound ServiceNow instance |
| `submitted_by_id` | Platform user UUID of the submitter |
| `snapshot` | Immutable review artifact |
| `snapshot_digest` | Exact serialized artifact digest |
| `review_status`, `execution_status` | Independent workflow states |
| `created_at` | Candidate registration timestamp |
| `reviewed_by_id`, `reviewed_at`, `review_notes` | Optional review identity, time and notes |
| `servicenow_sys_id`, `servicenow_number` | Optional verified native reference |

The snapshot comprises validated description, RCA and evidence attributes:

| Group | Fields |
| --- | --- |
| Descriptive | short_description, description |
| RCA | root_cause, cause_notes, confidence, workaround, fix_recommendation |
| Evidence | supporting_incident_sys_ids, minimum_incidents, evidence_fingerprint |
| References | category, business_service, configuration_item (optional) |
| Duplicate review | duplicate_review, including existing_problems_fingerprint and residual comparisons if present |

For non-null `duplicate_review`, review `existing_problems_fingerprint` and the
`comparisons` array. The supplied comparison model includes `problem_sys_id`,
`number`, `state`, `short_description`, `description`, `cause_notes` and
`reasons`. Treat all incident/Problem evidence as potentially sensitive data.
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

A reviewer cannot approve their own submission even if they have both
permissions. The review request schema forbids unknown fields. Approval returns
the persisted candidate view and does not create a ServiceNow Problem.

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

Uses the review request schema (the optional duplicate confirmation defaults to
false). Rejection records the decision and justification and returns the
persisted candidate view. A rejected candidate must not proceed to native Problem
creation.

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

The execution/reconciliation body requires a 64-character lowercase hexadecimal
digest and forbids unknown fields. It is not an arbitrary native Problem payload.

The following illustrative response represents the documented successful PDI
outcome for `PRB0040003` using redacted placeholders. It is based on the supplied
execution and routing result fields, not an unmodified captured response.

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

A repeated successful execution returned the same native Problem and
`routing.status = "already_assigned"`. Creation/link completion is not the
native Problem's resolution or closure. Routing can be null or require separate
review; inspect the individual assignee field rather than assuming a human was
selected.

| Execution response field | Interpretation |
| --- | --- |
| `candidate_id`, `snapshot_digest` | Persisted candidate and reviewed artifact identity |
| `review_status`, `execution_status` | Human decision and durable execution state |
| `servicenow_sys_id`, `servicenow_number` | Verified native Problem reference when available |
| `supporting_incidents_count`, `linked_incidents_count` | Expected evidence count and verified association progress |
| `execution_error` | Optional execution failure detail |
| `routing` | Separate routing result or null |

A routing result can contain verified group/user references, category, impact,
urgency, priority and optional error information. Severity values in the supplied
result dataclass are nullable strings. Do not infer an individual assignment,
priority change or verified fix from a completed execution status alone.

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

The service locates and verifies the existing native Problem by stored correlation
and payload. It requires the candidate to be in `reconciliation_required`
and does not create another native Problem. It returns the execution result,
including the existing verified reference if recovered. If recovery returns the
candidate to `created`, resume the normal execute/linking path as permitted by
state.

```mermaid
flowchart TD
    E["Execute approved candidate"] --> O{"Native creation verified?"}
    O -->|"Yes"| C["Persist verified Problem identity"]
    O -->|"Uncertain"| R["reconciliation_required"]
    R --> Call["POST candidate /reconcile"]
    Call --> V{"Unique matching record verified?"}
    V -->|"Yes"| C
    V -->|"No or ambiguous"| Hold["Preserve unresolved state / investigate"]
    C --> L["Execute or resume permitted linking"]
    L --> Done["Evaluate linked count and routing result"]

    classDef entry fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    classDef warn fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef ok fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    classDef bad fill:#FEE2E2,stroke:#DC2626,color:#7F1D1D,stroke-width:2px
    class E,Call,L entry
    class O,R,V warn
    class C,Done ok
    class Hold bad
```

> [!WARNING]
> An empty or ambiguous correlation lookup is not permission to issue another
> create. Inspect the recorded state and native records before taking further
> action. Do not reset a candidate or change its review digest merely to bypass
> a conflict.

---

## Error and state handling

| Class | Meaning / response behavior |
| --- | --- |
| Authentication denial (commonly 401) | Missing/invalid/expired token; inspect the actual dependency response and obtain a valid authorized token |
| 403 | Access request email mismatch or operation access policy denies authorization, including unauthorized Problem instance/role |
| 429 | Request quota or verification attempt/resend limit; wait for the applicable window or eligible resend |
| 404 | Candidate not found within the permitted context |
| 409 | Candidate conflict or integrity failure, such as incompatible state or snapshot |
| 422 | Request schema validation failure for invalid input |
| 500 | Unexpected candidate operation or analysis failure; investigate safe logs |

The Problem endpoint maps application access, lookup, integrity and conflict
exceptions to HTTP outcomes. Execution also returns persisted business statuses;
an HTTP success response does not prove all remote steps completed. Always
inspect the response and native evidence.

For example, the supplied candidate-operation exception mapping uses these
HTTP exception details for access denial and snapshot integrity failure:

```json
{
  "detail": "Problem Management access denied."
}
```

```json
{
  "detail": "Problem candidate snapshot integrity check failed."
}
```

These show the documented exception detail values; consult the installed
application's exception handlers and actual HTTP responses for the complete
serialized error envelope. Validation errors may contain a list of per-field
errors rather than a single message.

### Independent state axes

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

| Routing status | Interpretation |
| --- | --- |
| `assigned` | Verified routing change; may be group-only |
| `already_assigned` | Existing group preserved |
| `review_required` | Changed, ineligible or unverifiable target/evidence, or unresolved routing |
| `null` (no routing object) | Routing result was not produced for this outcome |

Inspect `routing.error` when available. Do not manually clear review or
execution state to bypass safeguards.

### Client recovery decisions

| Situation | Safe next step |
| --- | --- |
| Authentication or authorization denied | Correct credentials, identity or scope; do not retry indefinitely |
| Request validation fails | Correct data against the live schema |
| Snapshot mismatch or stale evidence | Inspect current candidate and evidence; obtain a fresh valid review where necessary |
| `reconciliation_required` | Reconcile the same approved candidate and inspect native records |
| `partial_failure` | Inspect checkpoints and errors; resume only eligible association work |
| `completed` with routing issue | Preserve verified native creation/linking; investigate routing separately |
| Connection failure or HTTP 500 after a write attempt | Inspect candidate state and native evidence before resending; do not assume no write occurred |

The native ServiceNow Problem lifecycle is a third, separate state domain.
See [Workflows](WORKFLOWS.md) for the PDI demonstration.

---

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

The scoped resource path is deployment-specific, defined in
[endpoints.py](../app/infrastructure/servicenow/endpoints.py). These are backend
integration paths, not public FastAPI endpoints. The backend also uses configured
identity/approval integration operations.

> [!CAUTION]
> Directly invoking remote writes bypasses platform controls. Use the authorized
> application workflows for normal testing; never publish integration credentials
> or send direct writes to an unauthorized instance.

Resolver request body:

```json
{
  "assignment_group": "Network Support",
  "category": "network",
  "subcategory": "dns"
}
```

The assignment service checks success/resolved flags, validates a group with a
32-character sys_id and a name, then uses verified reference values. It queries
group membership conservatively and checks the sole user's active status before
direct assignment.

**Code:** [ServiceNow client](../app/infrastructure/servicenow/client.py),
[assignment service](../app/infrastructure/servicenow/assignment_service.py),
[Problem write service](../app/infrastructure/servicenow/problem_write_service.py),
[incident link service](../app/infrastructure/servicenow/incident_link_service.py).

---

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

### Evidence to record during API verification

| Check | Expected evidence |
| --- | --- |
| Dry-run analysis | `dry_run=true`, `problems_created=0` |
| Candidate registration | Returned candidate UUID and SHA-256 snapshot digest |
| Review | Approved or rejected state with distinct reviewer |
| Execution | Verified native identity, independent link counts and routing result |
| Repeat execution | Same native Problem identity; no redundant create |
| Reconciliation | Existing verified native reference or preserved uncertain state |

Capture redacted API responses and authorized PDI evidence when documenting
results. Test only against development systems intended for this workflow.

Next: [AI Evaluation](AI_EVALUATION.md), for the detection/calibration and
evidence-quality methodology. See [Testing](TESTING.md) for regression and
failure-recovery coverage.

---

<p align="center">
  <a href="WORKFLOWS.md"><img src="https://img.shields.io/badge/Previous%3A%20Workflows-475569?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik0yMCAxMkg1IE0xMSA2bC02IDYgNiA2Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="28" alt="Previous: Workflows"></a>
  &nbsp;
  <a href="../README.md"><img src="https://img.shields.io/badge/Home-475569?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Im0zIDEwIDktNyA5IDcgTTUgOXYxMmgxNFY5IE0xMCAyMXYtN2g0djciLz48L3N2Zz4%3D&amp;logoColor=white" height="28" alt="Home"></a>
  &nbsp;
  <a href="AI_EVALUATION.md"><img src="https://img.shields.io/badge/Next%3A%20AI%20Evaluation-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik00IDEyaDE1IE0xMyA2bDYgNi02IDYiLz48L3N2Zz4%3D&amp;logoColor=white" height="28" alt="Next: AI Evaluation"></a>
</p>

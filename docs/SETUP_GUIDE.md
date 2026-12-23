# 01 · Setup Guide

[![Home](https://img.shields.io/badge/README-475569?style=for-the-badge&logo=github)](../README.md)
[![Next](https://img.shields.io/badge/Next-Architecture-2563EB?style=for-the-badge)](ARCHITECTURE.md)

> **Goal:** Bring up the backend, configure an authorized ServiceNow instance, and exercise the platform safely. The verified development environment used Windows, Python 3.11.4, PostgreSQL, Gemini, Ollama and a ServiceNow PDI.

## Contents

- [System requirements](#system-requirements)
- [Installation](#installation)
- [Configuration](#configuration)
- [PostgreSQL and migrations](#postgresql-and-migrations)
- [AI providers](#ai-providers)
- [ServiceNow configuration](#servicenow-configuration)
- [Start and validate](#start-and-validate)
- [Troubleshooting](#troubleshooting)

## System requirements

```mermaid
flowchart LR
    Dev["Developer / Swagger"] --> API["FastAPI<br/>local backend"]
    API --> DB[("PostgreSQL<br/>platform state")]
    API --> SN["ServiceNow PDI<br/>ITSM records"]
    API --> Local["Ollama<br/>local inference"]
    API -. optional cloud features .-> Cloud["Gemini"]
    API -. email delivery .-> Mail["Resend"]
    SN -. authenticated callbacks .-> API
    classDef core fill:#DBEAFE,stroke:#2563EB,color:#172554
    classDef store fill:#DCFCE7,stroke:#16A34A,color:#14532D
    classDef ext fill:#F3E8FF,stroke:#9333EA,color:#3B0764
    class API,Dev core
    class DB,SN store
    class Local,Cloud,Mail ext
```

| Requirement | Purpose | Needed for |
| --- | --- | --- |
| Python 3.11 | Runtime | Backend |
| Git | Source checkout | Installation |
| PostgreSQL | Platform users, approvals, candidates and event checkpoints | Persistence |
| ServiceNow PDI or authorized development instance | Native incidents, problems, identity, assignments and notifications | Live integration |
| Ollama | Local model inference and embeddings | Enabled local AI features |
| Gemini API key | Cloud classification and optional RCA, embeddings and causal detection | Enabled cloud AI features |
| Resend account and allowed sender | Transactional messages | Email workflows |

Use a dedicated development instance and a separate test database. No production credentials are needed to explore or run the mocked unit tests.

## Installation

### Windows PowerShell

```powershell
git clone https://github.com/ANSH-TAANK/servicenow-ai-platform.git
cd servicenow-ai-platform
python --version
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip check
```

If activation is blocked by script execution policy, use the virtual environment Python executable directly, or adjust policy for the current process only if permitted by your machine's security policy.

### macOS / Linux

```bash
git clone https://github.com/ANSH-TAANK/servicenow-ai-platform.git
cd servicenow-ai-platform
python3.11 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
```

The pinned [requirements](../requirements.txt) match the validated Windows environment. They include application and development/test dependencies. A fresh installation on other operating systems has not been independently verified. Do not upgrade providers or frameworks merely to remove a warning; validate compatibility before changing pins.

### Main validated dependency versions

| Package | Version |
| --- | --- |
| FastAPI | 0.138.1 |
| Uvicorn | 0.49.0 |
| Pydantic | 2.13.4 |
| SQLAlchemy | 2.0.51 |
| Alembic | 1.18.5 |
| asyncpg | 0.31.0 |
| HTTPX | 0.28.1 |
| google-genai | 2.10.0 |
| ollama | 0.6.2 |
| Resend | 2.34.0 |
| Pytest | 9.1.1 |

## Configuration

Copy [`.env.example`](../.env.example) into a local `.env` if it is absent.

```powershell
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
}
git check-ignore .env
```

Linux/macOS: `cp -n .env.example .env`.

Never overwrite a working local environment accidentally. The template documents variables, not actual credentials. The source of truth for parsing, defaults and validation is [core/settings.py](../app/core/settings.py) and [core/config.py](../app/core/config.py).

| Group | Variables | Configuration |
| --- | --- | --- |
| Application | APP_NAME, APP_VERSION, APP_ENV, DEBUG, API_V1_PREFIX | Development runtime; API prefix initially /api/v1 |
| HTTP/logging | HTTP_TIMEOUT, LOG_LEVEL | Network timeout and logging verbosity |
| Database | DB_HOST, DB_PORT, DB_NAME, DB_USERNAME, DB_PASSWORD | PostgreSQL connection |
| Database pool | DB_POOL_SIZE, DB_MAX_OVERFLOW, DB_POOL_TIMEOUT, DB_POOL_RECYCLE, DB_ECHO | Connection reuse, capacity, timeout and diagnostic SQL |
| Core AI | DEFAULT_AI_PROVIDER, GEMINI_API_KEY, GEMINI_MODEL, OLLAMA_BASE_URL, OLLAMA_MODEL | Configure primary inference and local fallback |
| Embeddings | EMBEDDING_ENABLED, OLLAMA_EMBEDDING_MODEL, GEMINI_EMBEDDING_ENABLED, GEMINI_EMBEDDING_MODEL, EMBEDDING_TIMEOUT | Semantic similarity; only enable cloud embeddings if permitted |
| RCA/causal detection | GEMINI_RCA_ENABLED, PROBLEM_CAUSAL_DETECTION_ENABLED | Optional cloud RCA and experimental causal detector selection |
| ServiceNow | SERVICENOW_URL, SERVICENOW_USERNAME, SERVICENOW_PASSWORD, SERVICENOW_TABLE | Target authorized instance and integration identity |
| JWT | ACCESS_TOKEN_SECRET, REFRESH_TOKEN_SECRET, JWT_ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES, REFRESH_TOKEN_EXPIRE_DAYS | Separate signing secrets and token lifetime |
| Callback security | WEBHOOK_API_KEY | Authenticate configured incoming integrations |
| Email | EMAIL_PROVIDER, RESEND_API_KEY, EMAIL_FROM_NAME, EMAIL_FROM_ADDRESS, EMAIL_TEST_MODE, EMAIL_TEST_RECIPIENT | Delivery configuration and development recipient redirection |
| Problem authorization | PROBLEM_AUTHORIZED_INSTANCE_URL, PROBLEM_SUBMITTER_USER_IDS, PROBLEM_REVIEWER_USER_IDS | Explicit instance allowlist and platform-user allowlists |

Generate separate random secrets locally (run the command independently for each secret). Do not paste the output into the repository, documentation or screenshots.

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Configure email testing with the allowed testing sender and verified recipient. For real delivery, configure a verified sender/domain and disable test routing only after validating the configuration and recipient policy. The test mode is not proof of successful multi-user production delivery.

## PostgreSQL and migrations

Create a development database such as `servicenow_ai_platform` using pgAdmin or a privileged local psql session. Set `DB_NAME` to that database, then configure the role and access in the local environment.

```sql
CREATE DATABASE servicenow_ai_platform;
```

Use a suitable application account; the statement above does not itself create or grant permissions to one.

```powershell
python -m alembic upgrade head
python -m alembic current
python -m alembic heads
```

The verified revision was `5ad72112d5e6 (head)` on 23 December 2026. The two most recent migrations add candidate approval/execution persistence and incident-link checkpoints.

```mermaid
flowchart LR
    Base["Users & identity<br/>approval / OTP"] --> Events["Incident resolution<br/>events"]
    Events --> Candidate["ddc873ff69e6<br/>Problem candidates"]
    Candidate --> Links["5ad72112d5e6<br/>Incident-link checkpoints"]
    classDef base fill:#E0F2FE,stroke:#0284C7,color:#0C4A6E
    classDef recent fill:#DCFCE7,stroke:#16A34A,color:#14532D
    class Base,Events base
    class Candidate,Links recent
```

Diagram is a conceptual progression, not a complete revision graph. Use [alembic/versions](../alembic/versions/) and Alembic history for exact parent revision relationships.

Before running database tests, choose a dedicated test database and apply migrations to it. The transaction-isolated fixtures do not substitute for selecting a non-production database. See [Testing](TESTING.md).

## AI providers

The validated local configuration used `gemini-2.5-flash`, `qwen2.5:3b` and `nomic-embed-text`. These are observed model choices, not a guarantee of ongoing external availability.

```powershell
ollama pull qwen2.5:3b
ollama pull nomic-embed-text
ollama list
```

Ensure the local Ollama server is running on the configured URL, normally `http://localhost:11434`. If using Gemini, supply a valid key and a supported configured generation model. Keep cloud RCA/embedding/causal options disabled until data handling is authorized.

| Mode | Configuration intent |
| --- | --- |
| Incident prediction | Gemini primary in the demonstrated setup; Ollama and deterministic rules provide alternate paths |
| Standard Problem analysis | Semantic embedding when enabled, deterministic detection when embedding infrastructure is unavailable or disabled |
| Cloud RCA | Opt in via GEMINI_RCA_ENABLED; otherwise use registered local/rule-based RCA providers |
| Experimental causal detector | Explicitly enable PROBLEM_CAUSAL_DETECTION_ENABLED only for an approved experiment |
| Gemini embedding fallback | Opt in separately and configure a supported embedding model; do not mix incompatible vector spaces |

## ServiceNow configuration

The backend is not a ServiceNow application installer. The companion scoped application and PDI administration setup must be configured independently.

### Required integration checklist

- [ ] Instance URL and integration account are correct and dedicated to the authorized environment.
- [ ] The integration identity can read/write only the records required by the relevant workflows.
- [ ] Native incident/problem tables and reference fields are available.
- [ ] The configured incident origin field `u_created_from` can record `fastapi_ai_platform`.
- [ ] Scoped assignment routing Scripted REST resource is deployed and accessible.
- [ ] Active support groups and memberships exist, with assignment eligibility checked.
- [ ] Enterprise identity lookup and approval/provisioning callback paths have been configured in the companion application.
- [ ] The callback sender and backend agree on the webhook authentication configuration.
- [ ] Native priority rules, SLA definitions and notifications are configured as required by the PDI demonstration.
- [ ] Separate authorized Problem submitter/reviewer platform accounts are verified and mapped; use their platform UUIDs, not ServiceNow sys_ids.
- [ ] PROBLEM_AUTHORIZED_INSTANCE_URL matches the configured normalized HTTPS instance URL. Blank/mismatched authorization denies Problem access.
- [ ] Native agents responsible for confirmation and resolution receive only the necessary Problem Management permissions.

The routing adapter calls the scoped resource declared in [endpoints.py](../app/infrastructure/servicenow/endpoints.py). The instance, its credentials and any deployed scoped application definitions are deliberately not included in this public documentation.

For callbacks from a PDI to a locally running backend, provide an explicitly authorized reachable HTTPS integration endpoint; localhost on the ServiceNow server is not the developer's machine. Never expose a debug server as an unrestricted public service.

## Start and validate

```powershell
python -m uvicorn app.main:app --reload
```

| Tool | URL |
| --- | --- |
| Swagger UI | http://127.0.0.1:8000/docs |
| ReDoc | http://127.0.0.1:8000/redoc |
| OpenAPI | http://127.0.0.1:8000/openapi.json |

Suggested validation order:

1. Inspect startup logs and the available health endpoints in Swagger.
2. Register an authorized development user, verify email, complete access approval/mapping and obtain a token.
3. Submit a harmless incident issue in the PDI and verify its caller, routing and source.
4. Prepare eligible resolved/closed lab incidents with documented cause and mitigation.
5. Run read-only Problem analysis before submitting any candidate.
6. Verify a distinct reviewer is authorized; inspect evidence and potential duplicate review.
7. Execute only the approved candidate; verify Problem number, links, routing and repeat behavior.

See [Workflows](WORKFLOWS.md) and [API Reference](API_REFERENCE.md) for the actual sequence.

## Troubleshooting

| Symptom | First checks |
| --- | --- |
| Could not import application | Correct repository directory, virtual environment, pinned install and Python version |
| Database connection refused | PostgreSQL running, host/port, credentials and database existence |
| Missing database relation | Alembic target database and head revision |
| Gemini provider initialization or request error | Key validity, model availability, quotas and allowed processing policy; examine fallback logs |
| Ollama model not found | Ollama running, exact configured name and `ollama list` |
| ServiceNow 401/403 | Integration account, credentials, ACLs, scoped resource access and instance URL |
| Problem access forbidden | Explicit instance authorization, platform allowlists, active/verified/mapped and approved users; no self-review |
| No recurring patterns | Source marker, state, lookback timestamps, threshold, close-note evidence and actual detector selection |
| Candidate requires review or reconciliation | Inspect stored state and current evidence; never reset statuses to force creation |
| Email not delivered | Sender verification, test recipient routing, provider credentials and service logs |
| TestClient deprecation warning | Known validation warning; evaluate dependency upgrades separately |

Do not resolve permission failures by assigning administrative roles wholesale, weakening authentication, or switching the application to production credentials.

---

[![Home](https://img.shields.io/badge/README-475569?style=for-the-badge&logo=github)](../README.md)
[![Next](https://img.shields.io/badge/Next-Architecture-2563EB?style=for-the-badge)](ARCHITECTURE.md)

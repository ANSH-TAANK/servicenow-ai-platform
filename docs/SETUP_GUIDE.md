# 01 · Setup Guide

<p align="center">
  <a href="../README.md"><img src="https://img.shields.io/badge/Home-475569?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Im0zIDEwIDktNyA5IDcgTTUgOXYxMmgxNFY5IE0xMCAyMXYtN2g0djciLz48L3N2Zz4%3D&amp;logoColor=white" height="28" alt="Home"></a>
  &nbsp;
  <a href="ARCHITECTURE.md"><img src="https://img.shields.io/badge/Next%3A%20Architecture-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik00IDEyaDE1IE0xMyA2bDYgNi02IDYiLz48L3N2Zz4%3D&amp;logoColor=white" height="28" alt="Next: Architecture"></a>
</p>

> [!NOTE]
> **Goal:** Bring up the backend, configure an authorized ServiceNow instance,
> and exercise the platform safely. The verified development environment used
> Windows, Python 3.11.4, PostgreSQL, Gemini, Ollama and a ServiceNow PDI.

The instructions below distinguish backend installation from live ServiceNow
integration. Complete the local setup first; the companion application and
its scoped integrations require their own ServiceNow configuration.

## Contents

<p align="left">
  <a href="#system-requirements"><img src="https://img.shields.io/badge/System%20requirements-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxyZWN0IHg9IjQiIHk9IjQiIHdpZHRoPSIxNiIgaGVpZ2h0PSIxNiIgcng9IjIiLz48cGF0aCBkPSJNOCA5aDggTTggMTNoOCBNOCAxN2g1Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="24" alt="System requirements"></a>
  &nbsp;
  <a href="#installation"><img src="https://img.shields.io/badge/Installation-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik0xMiAzdjEyIE03IDEwbDUgNSA1LTUgTTQgMTZ2NWgxNnYtNSIvPjwvc3ZnPg%3D%3D&amp;logoColor=white" height="24" alt="Installation"></a>
  &nbsp;
  <a href="#configuration"><img src="https://img.shields.io/badge/Configuration-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik00IDZoMTYgTTQgMTJoMTYgTTQgMThoMTYiLz48Y2lyY2xlIGN4PSI4IiBjeT0iNiIgcj0iMiIgZmlsbD0id2hpdGUiLz48Y2lyY2xlIGN4PSIxNiIgY3k9IjEyIiByPSIyIiBmaWxsPSJ3aGl0ZSIvPjxjaXJjbGUgY3g9IjEwIiBjeT0iMTgiIHI9IjIiIGZpbGw9IndoaXRlIi8%2BPC9zdmc%2B&amp;logoColor=white" height="24" alt="Configuration"></a>
  &nbsp;
  <a href="#postgresql-and-migrations"><img src="https://img.shields.io/badge/PostgreSQL%20and%20migrations-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxlbGxpcHNlIGN4PSIxMiIgY3k9IjYiIHJ4PSI4IiByeT0iMyIvPjxwYXRoIGQ9Ik00IDZ2MTJjMCAxLjcgMy42IDMgOCAzczgtMS4zIDgtM1Y2IE00IDEyYzAgMS43IDMuNiAzIDggM3M4LTEuMyA4LTMiLz48L3N2Zz4%3D&amp;logoColor=white" height="24" alt="PostgreSQL and migrations"></a>
</p>

<p align="left">
  <a href="#ai-providers"><img src="https://img.shields.io/badge/AI%20providers-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik0xMiAybDIuNSA3LjVMMjIgMTJsLTcuNSAyLjVMMTIgMjJsLTIuNS03LjVMMiAxMmw3LjUtMi41eiIvPjwvc3ZnPg%3D%3D&amp;logoColor=white" height="24" alt="AI providers"></a>
  &nbsp;
  <a href="#servicenow-configuration"><img src="https://img.shields.io/badge/ServiceNow%20configuration-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxyZWN0IHg9IjMiIHk9IjQiIHdpZHRoPSIxOCIgaGVpZ2h0PSI3IiByeD0iMiIvPjxyZWN0IHg9IjMiIHk9IjEzIiB3aWR0aD0iMTgiIGhlaWdodD0iNyIgcng9IjIiLz48cGF0aCBkPSJNNyA3LjVoLjAxIE03IDE2LjVoLjAxIE0xMSA3LjVoNiBNMTEgMTYuNWg2Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="24" alt="ServiceNow configuration"></a>
  &nbsp;
  <a href="#start-and-validate"><img src="https://img.shields.io/badge/Start%20and%20validate-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxjaXJjbGUgY3g9IjEyIiBjeT0iMTIiIHI9IjkiLz48cGF0aCBkPSJtOCAxMiAzIDMgNS02Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="24" alt="Start and validate"></a>
  &nbsp;
  <a href="#ngrok-for-local-servicenow-callbacks"><img src="https://img.shields.io/badge/ngrok%20callback%20setup-2563EB?style=flat&amp;logo=ngrok&amp;logoColor=white" alt="ngrok callback setup" height="25"></a>
  &nbsp;
  <a href="#troubleshooting"><img src="https://img.shields.io/badge/Troubleshooting-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxjaXJjbGUgY3g9IjEyIiBjeT0iMTIiIHI9IjkiLz48cGF0aCBkPSJNOSA5YTMgMyAwIDAgMSA2IDBjMCAyLTMgMi0zIDUgTTEyIDE3aC4wMSIvPjwvc3ZnPg%3D%3D&amp;logoColor=white" height="24" alt="Troubleshooting"></a>
</p>

---

## System requirements

```mermaid
flowchart LR
    Dev["Browser / Swagger"] --> API["FastAPI<br/>local backend"]
    Dev --> UI["Local ITSM workspace<br/>port 5177"]
    UI --> API
    API --> DB[("PostgreSQL<br/>platform state")]
    API --> SN["ServiceNow PDI<br/>ITSM records"]
    API --> Local["Ollama<br/>local inference"]
    API -. optional cloud features .-> Cloud["Gemini"]
    API -. email delivery .-> Mail["Resend"]
    SN -. "Authenticated HTTPS callbacks" .-> Tunnel["Authorized HTTPS endpoint<br/>ngrok for local PDI testing"]
    Tunnel -. "Forward to local port 8000" .-> API
    classDef core fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    classDef store fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    classDef ext fill:#F3E8FF,stroke:#9333EA,color:#581C87,stroke-width:2px
    class API,Dev,UI core
    class DB,SN store
    class Local,Cloud,Mail,Tunnel ext
```

| Requirement | Purpose | Needed for |
| --- | --- | --- |
| Python 3.11 | Runtime | Backend |
| Node.js 20 or newer | Local workspace server | Browser-based ITSM workspace |
| Git | Source checkout | Installation |
| PostgreSQL | Platform users, approvals, candidates and event checkpoints | Persistence |
| ServiceNow PDI or authorized development instance | Native incidents, problems, identity, assignments and notifications | Live integration |
| Ollama | Local model inference and embeddings | Enabled local AI features |
| Gemini API key | Cloud classification and optional RCA, embeddings and causal detection | Enabled cloud AI features |
| Resend account and allowed sender | Transactional messages | Email workflows |
| ngrok (separate utility) or equivalent authorized HTTPS endpoint | Cloud-to-local callback transport | Live PDI callbacks when FastAPI is not otherwise reachable |

Use a dedicated development instance and a separate test database.
No production credentials are needed to explore or run the mocked unit tests.

### Installation order

```mermaid
flowchart LR
    A["1. Clone and install"] --> B["2. Configure environment"]
    B --> C["3. Prepare database"]
    C --> D["4. Prepare AI providers"]
    D --> E["5. Configure ServiceNow"]
    E --> F["6. Start and validate"]

    classDef step fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    classDef integration fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef ready fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px

    class A,B,C,D step
    class E integration
    class F ready
```

---

## Installation

### Windows PowerShell

```powershell
git clone https://github.com/ANSH-TAANK/servicenow-ai-platform.git
cd servicenow-ai-platform
python --version
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m pip check
```

If activation is blocked by PowerShell script execution policy, it is not
necessary to alter that policy. Use the virtual environment executable directly:

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\venv\Scripts\python.exe -m pip check
```

Run subsequent Python commands with that executable if the environment
has not been activated.

### macOS / Linux

```bash
git clone https://github.com/ANSH-TAANK/servicenow-ai-platform.git
cd servicenow-ai-platform
python3.11 --version
python3.11 -m venv venv
source venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pip check
```

Confirm the interpreter belongs to the intended virtual environment:

```bash
python -c "import sys; print(sys.executable); print(sys.version)"
```

The pinned [requirements](../requirements.txt) match the validated Windows environment. They include application and development/test dependencies. A fresh installation on other operating systems has not been independently verified. Do not upgrade providers or frameworks merely to remove a warning; validate compatibility before changing pins.

### Main validated dependency versions

This table describes the validated dependency snapshot, not the latest available releases.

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

---

## Configuration

Copy [`.env.example`](../.env.example) into a local `.env` if it is absent.

```powershell
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
}
git check-ignore .env
```

For macOS/Linux:

```bash
if [ ! -f .env ]; then
  cp .env.example .env
fi
git check-ignore .env
```

`git check-ignore .env` should report the ignored path. Check that no actual
environment files are tracked:

```bash
git ls-files -- .env .env.test
```

Expected: no tracked files listed. Ignore rules do not remove older commits
or revoke previously exposed credentials.

Never overwrite a working local environment accidentally. The template documents variables, not actual credentials. The source of truth for parsing, defaults and validation is [core/settings.py](../app/core/settings.py) and [core/config.py](../app/core/config.py).

| Group | Variables | Configuration |
| --- | --- | --- |
| Application | `APP_NAME`, `APP_VERSION`, `APP_ENV`, `DEBUG`, `API_V1_PREFIX` | Development runtime; API prefix initially /api/v1 |
| HTTP/logging | `HTTP_TIMEOUT`, `LOG_LEVEL` | Network timeout and logging verbosity |
| Database | `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USERNAME`, `DB_PASSWORD` | PostgreSQL connection |
| Database pool | `DB_POOL_SIZE`, `DB_MAX_OVERFLOW`, `DB_POOL_TIMEOUT`, `DB_POOL_RECYCLE`, `DB_ECHO` | Connection reuse, capacity, timeout and diagnostic SQL |
| Core AI | `DEFAULT_AI_PROVIDER`, `GEMINI_API_KEY`, `GEMINI_MODEL`, `OLLAMA_BASE_URL`, `OLLAMA_MODEL` | Configure primary inference and local fallback |
| Embeddings | `EMBEDDING_ENABLED`, `OLLAMA_EMBEDDING_MODEL`, `GEMINI_EMBEDDING_ENABLED`, `GEMINI_EMBEDDING_MODEL`, `EMBEDDING_TIMEOUT` | Semantic similarity; only enable cloud embeddings if permitted |
| RCA/causal detection | `GEMINI_RCA_ENABLED`, `PROBLEM_CAUSAL_DETECTION_ENABLED` | Optional cloud RCA and experimental causal detector selection |
| ServiceNow | `SERVICENOW_URL`, `SERVICENOW_USERNAME`, `SERVICENOW_PASSWORD`, `SERVICENOW_TABLE` | Target authorized instance and integration identity |
| OAuth2 / JWT authentication | `ACCESS_TOKEN_SECRET`, `REFRESH_TOKEN_SECRET`, `JWT_ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES`, `REFRESH_TOKEN_EXPIRE_DAYS` | Separate signing secrets and token lifetimes for the platform bearer-token scheme |
| Callback security | `WEBHOOK_API_KEY` | Authenticate configured incoming integrations |
| Email | `EMAIL_PROVIDER`, `RESEND_API_KEY`, `EMAIL_FROM_NAME`, `EMAIL_FROM_ADDRESS`, `EMAIL_TEST_MODE`, `EMAIL_TEST_RECIPIENT` | Delivery configuration and development recipient redirection |
| Problem authorization | `PROBLEM_AUTHORIZED_INSTANCE_URL`, `PROBLEM_SUBMITTER_USER_IDS`, `PROBLEM_REVIEWER_USER_IDS` | Explicit instance allowlist and platform-user allowlists |

### Configuration safety

Start with optional cloud-based RCA, embedding fallback and causal detection
disabled unless the incident data has been approved for external processing.
Use the template's parsing format for configuration values, especially lists
of platform user IDs. Configure development email routing before exercising
registration and access workflows.

Generate separate random secrets locally (run the command independently for
each secret). Do not paste the output into the repository, documentation
or screenshots.

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Treat credentials previously committed to Git as exposed: if still in use, rotate them in the actual provider/database and update only local configuration. Do not commit real values or assume deleting a file removes historical exposure. Startup secret-strength enforcement is not included in this release.

Configure email testing with the allowed testing sender and verified recipient. For real delivery, configure a verified sender/domain and disable test routing only after validating the configuration and recipient policy. The test mode is not proof of successful multi-user production delivery.

---

## PostgreSQL and migrations

Create a new development database using pgAdmin or a local administrator
session in `psql`. Do not run the creation commands over an existing database.

For a **fresh local setup**, the following example creates a dedicated login
role. Run the SQL as an authorized PostgreSQL administrator:

```sql
CREATE ROLE servicenow_ai_app LOGIN;
```

In the interactive `psql` client, set its password without including it in a
SQL file or repository:

```text
\password servicenow_ai_app
```

Create the development database owned by the role:

```sql
CREATE DATABASE servicenow_ai_platform OWNER servicenow_ai_app;
```

Set `DB_NAME=servicenow_ai_platform` and
`DB_USERNAME=servicenow_ai_app` in your local environment, and configure
`DB_HOST`, `DB_PORT` and the password for your installation. An existing,
appropriately configured application role and database can be reused
instead. Do not grant broad administrative permissions merely to make
migrations succeed.

### Apply the schema migrations

```powershell
python -m alembic upgrade head
python -m alembic current
python -m alembic heads
```

The verified migration head is `b7e1c2d3f4a5 (head)`. Upgrade from v0.3.0 to add the persistent rate-limit and revocable authentication-session tables without replacing existing identity or Problem records. The latest corrective migration ensures that `users.is_verified` exists on fresh installations and preserves existing verification values. For an existing installation, stop the app, back up the intended database, apply migrations, restart, and sign in again. Old JWTs without a stored session are no longer accepted.

```mermaid
flowchart LR
    Base["Users & identity<br/>approval / OTP"] --> Events["Incident resolution<br/>events"]
    Events --> Candidate["ddc873ff69e6<br/>Problem candidates"]
    Candidate --> Links["5ad72112d5e6<br/>Incident-link checkpoints"]
    Links --> Limits["71f4a93c2b80<br/>Persistent rate limits"]
    Limits --> Sessions["c84a21e9b6d7<br/>Revocable auth sessions"]
    Sessions --> Verification["b7e1c2d3f4a5<br/>User verification column"]
    classDef base fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    classDef recent fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    class Base,Events base
    class Candidate,Links,Limits,Sessions,Verification recent
```

Diagram is a conceptual progression, not a complete revision graph. Use [alembic/versions](../alembic/versions/) and Alembic history for exact parent revision relationships.

### Development and test database separation

- Create a separate database for tests using a suitable local account.
- Configure the application's database settings to point to that test
  database before running migration or test commands.
- Verify the effective target before execution; do not assume an arbitrary
  `.env.test` file is automatically loaded.
- Transaction-isolated fixtures help prevent test collisions, but do not
  substitute for selecting a non-production database.

See [Testing and validation](TESTING.md). The security session concurrency test uses independent committed database sessions and removes its unique test user in teardown; use a dedicated test database, not production.

---

## AI providers

The validated local configuration used `gemini-2.5-flash`,
`qwen2.5:3b` and `nomic-embed-text`. These are observed model choices,
not a guarantee of ongoing external availability.

### Local models

If local generation or embeddings are enabled, install the configured
models using Ollama.

```powershell
ollama pull qwen2.5:3b
ollama pull nomic-embed-text
ollama list
```

Ensure the local Ollama server is running on the configured URL, normally
`http://localhost:11434`. If using Gemini, supply a valid key and a supported
configured generation model.

### Optional cloud features

Keep cloud RCA, Gemini embedding fallback and causal options disabled
until data handling is authorized. Configure the primary provider and
model names to match the installed or available models.

| Mode | Configuration intent |
| --- | --- |
| Incident prediction | Gemini primary in the demonstrated setup; Ollama and deterministic rules provide alternate paths |
| Standard Problem analysis | Semantic embedding when enabled, deterministic detection when embedding infrastructure is unavailable or disabled |
| Cloud RCA | Opt in via `GEMINI_RCA_ENABLED`; consult the configured RCA provider path when disabled |
| Optional causal detector | Explicitly enable `PROBLEM_CAUSAL_DETECTION_ENABLED` only when authorized; current runtime selects Gemini causal detection with Ollama causal fallback disabled |
| Gemini embedding fallback | Opt in separately and configure a supported embedding model; do not mix incompatible vector spaces |

---

## ServiceNow configuration

The backend is not a ServiceNow application installer. The companion
scoped application and PDI administration setup must be configured
independently.

The native companion application is available through the installation preview
on GitHub. Download the package, extract it and follow its included
`docs/INSTALLATION.md` in an authorized development instance. Fresh-instance
validation is pending.

<a href="https://github.com/ANSH-TAANK/servicenow-ai-platform/releases/tag/servicenow-preview-2026-12-31"><img src="https://img.shields.io/badge/Installation%20Package-007F73?style=flat&amp;logo=github&amp;logoColor=white" height="28" alt="Installation package"></a>

### Required integration checklist

- [ ] Instance URL and integration account are correct and dedicated to the authorized environment.
- [ ] The integration identity can read/write only the records required by the relevant workflows.
- [ ] Native incident/problem tables and reference fields are available.
- [ ] The configured incident origin field `u_created_from` can record `fastapi_ai_platform`.
- [ ] Scoped assignment routing Scripted REST resource is deployed and accessible.
- [ ] Active support groups and memberships exist, with assignment eligibility checked.
- [ ] Enterprise identity lookup and approval/provisioning callback paths have been configured in the companion application.
- [ ] The callback sender and backend agree on the webhook authentication configuration.
- [ ] All callback targets use an authorized reachable HTTPS base URL and the correct mounted API paths; for local PDI testing, configure the running ngrok tunnel as described below.
- [ ] Native priority rules, SLA definitions and notifications are configured as required by the PDI demonstration.
- [ ] Separate authorized Problem submitter/reviewer platform accounts are verified and mapped; use their platform UUIDs, not ServiceNow sys_ids.
- [ ] `PROBLEM_AUTHORIZED_INSTANCE_URL` matches the configured normalized HTTPS instance URL. Blank/mismatched authorization denies Problem access.
- [ ] Native agents responsible for confirmation and resolution receive only the necessary Problem Management permissions.

The routing adapter calls the scoped resource declared in [endpoints.py](../app/infrastructure/servicenow/endpoints.py). The instance credentials and private deployment configuration are deliberately not included in this public documentation. The installation preview above contains sanitized configuration and demonstration data. Review the installation guide and validate the imported configuration before use.

### Configured assignment groups and managers

The original PDI setup was confirmed on **20 November 2026** with the following
12 groups, managers and memberships configured. The table records that lab
configuration, not a live user directory. Verify names, active membership
and current manager references in the destination instance before relying
on the mapping.

| Assignment group | Configured group manager |
| --- | --- |
| IT Service Desk | Aarav Sharma |
| Network Support | Rohan Mehta |
| Application Support | Priya Kapoor |
| End User Computing | Karan Malhotra |
| Database Support | Neha Verma |
| IT Operations Management | Vikram Singh |
| Facilities Management | Aman Gupta |
| Facilities Maintenance | Raj Khanna |
| HR & Payroll | Simran Arora |
| Workplace Services | Aditya Bansal |
| Physical Security | Kabir Sethi |
| Finance Operations | Ananya Jain |

> [!NOTE]
> A group manager is an administrative ownership reference. It is not an
> unconditional auto-assignment target. The application resolves the group
> against ServiceNow and selects an individual only when membership is
> unambiguous and the sole candidate is active. Group names, manager names
> and memberships are instance-specific, not hard-coded ownership guarantees.

See [Workflows — Structured incident fields](WORKFLOWS.md#structured-incident-fields)
and [ADR-009](DESIGN_DECISIONS.md#adr-009--cause-based-routing-and-conservative-auto-assignment)
for the runtime assignment policy.

For callbacks from a PDI to a locally running backend, follow
[ngrok for local ServiceNow callbacks](#ngrok-for-local-servicenow-callbacks)
after starting FastAPI. Localhost on a ServiceNow server is not the developer's
machine. An independently deployed, authorized HTTPS backend does not require
ngrok solely for callback delivery.

---

## Start and validate

```powershell
python -m uvicorn app.main:app --reload
```

This command is intended for local development. Keep the development
server bound to its local default interface unless a different, secured
network configuration has been explicitly planned.

| Tool | URL |
| --- | --- |
| Swagger UI | http://127.0.0.1:8000/docs |
| ReDoc | http://127.0.0.1:8000/redoc |
| OpenAPI | http://127.0.0.1:8000/openapi.json |
| ITSM workspace | http://127.0.0.1:5177 (after starting the frontend) |

### Daily startup in three terminals

Complete the installation, environment configuration, database migrations
and ServiceNow setup above once before starting the services. Keep PostgreSQL
running and start Ollama separately if your configured AI features use it.

From the repository root on Windows, open Terminal 1 for FastAPI:

```powershell
.\venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

For ordinary local development without inbound callbacks, `--reload` can be
used instead.

Open Terminal 2 for the authorized development tunnel. Install and authenticate
ngrok first and apply the callback-only ingress restrictions described in the
[ngrok section](#ngrok-for-local-servicenow-callbacks):

```powershell
ngrok http 8000
```

Use the current HTTPS forwarding URL in the PDI's callback configuration.
Skip this terminal for local-only API tests that do not require inbound callbacks.

Open Terminal 3 for the frontend:

```powershell
node --version
node frontend/server.mjs
```

Node.js 20 or newer is required. No npm install or frontend build is needed.
Keep the processes in separate terminals. The frontend connects to the API on
port 8000 and is served locally on port 5177. Open
[http://127.0.0.1:5177](http://127.0.0.1:5177), go to **Tools → Settings**, reload
OpenAPI if needed and run a health check. Use the [frontend guide](../frontend/README.md)
for login, token handling, request history and test commands.

When finishing, close the tunnel first, then stop the frontend and backend
with Ctrl+C in their respective terminals. Do not tunnel port 5177.

### ngrok for local ServiceNow callbacks

**Purpose:** ServiceNow sends approval/provisioning and incident-resolution
callbacks to the platform. The PDI runs remotely, so its own loopback address
cannot reach a local computer's FastAPI process. An authorized public HTTPS
endpoint carries these events to the running backend.

```mermaid
flowchart LR
    SN["ServiceNow PDI"] -->|"Authenticated HTTPS callback"| T["ngrok HTTPS endpoint"]
    T -->|"Tunnel forwards to port 8000"| API["FastAPI on 127.0.0.1"]
    API --> V["Webhook authentication and event validation"]
    V --> S["Application workflow"]
    S --> DB[("PostgreSQL")]
    S -. "Applicable notification attempt" .-> Email["Resend"]

    classDef external fill:#F3E8FF,stroke:#9333EA,color:#581C87,stroke-width:2px
    classDef core fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    classDef store fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    class SN,T,Email external
    class API,V,S core
    class DB store
```

#### 1. Install and authenticate ngrok

Install ngrok according to its [official Windows instructions](https://ngrok.com/download/windows)
or the [CLI quickstart](https://ngrok.com/docs/gateway/endpoints/agent-cli-quickstart)
for your operating system. Confirm it is available on your PATH:

```powershell
ngrok version
```

If the agent has not been authenticated, use your own authtoken from the
ngrok dashboard once:

```powershell
ngrok config add-authtoken YOUR_AUTHTOKEN
```

Replace the placeholder locally; do not share the real token in chat,
documentation, command output captures, or version control. The ngrok agent's
credential is distinct from ServiceNow credentials and `WEBHOOK_API_KEY`.
ngrok is installed independently; do not add it to Python
`requirements.txt`.

#### 2. Start FastAPI and the tunnel

Terminal 1, from the project root with the virtual environment active
and PostgreSQL running:

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Terminal 2:

```powershell
ngrok http 8000
```

Use the HTTPS forwarding URL printed by the agent. The actual hostname is
account/configuration-specific; an example placeholder is
`https://your-ngrok-host.example`. Do not copy a placeholder hostname into
the PDI. Keep the backend and tunnel running; if FastAPI uses a different port,
change the tunnel's local port to match.

#### 3. Configure the PDI callback targets

1. In the deployed companion application and native incident-resolution
   integration, locate the configured outbound callback URL(s).
2. Set the current ngrok HTTPS URL as the backend base URL while preserving
   the corresponding API endpoint path. Check local Swagger/OpenAPI and the
   mounted routers for the exact paths. The manual approval decision router
   is documented in [API Reference](API_REFERENCE.md#manual-enterprise-access-decision-callback).
   Do not guess the incident-resolution path or create a new endpoint.
3. Configure the sender to use the existing webhook authentication expected
   by [webhook_auth.py](../app/api/dependencies/webhook_auth.py). Its key must
   match `WEBHOOK_API_KEY` in the backend's private configuration. Do not
   substitute an ngrok authtoken or a platform user's JWT for this key.
4. Verify that every affected callback uses the correct base URL, path,
   method, header, and event schema. Recheck the URL after restarting the
   agent, and update callback targets if the forwarding URL changed.

The exact PDI script, property, or REST message holding a URL is deployment
specific. Verify the companion configuration; do not hard-code a temporary
tunnel URL or private credentials into the repository.

#### 4. Validate the incoming callback

- Confirm FastAPI starts and its local API documentation is accessible.
- Confirm the ngrok session reports an active forwarding endpoint.
- Use an authorized PDI test request to exercise manual approval and rejection.
  Check native decision, provisioning and callback outcomes independently,
  then check backend logs, persisted decision state, and email attempt.
- Resolve a controlled test incident and check callback processing, event
  persistence, and the configured resolution email.
- If a callback is not received, inspect the sender's HTTP result and the
  backend/tunnel logs before retrying. Do not create a replacement incident
  or reset an approval simply to trigger another event.

| Workflow | When a local tunnel is unavailable and no other reachable endpoint exists |
| --- | --- |
| Local authentication, AI predictions, outbound ServiceNow REST requests | Not inherently dependent on the tunnel; normal prerequisites still apply |
| Manual approval and provisioning synchronization | Callback cannot reach local FastAPI; platform access state may remain incomplete |
| Manual approval/rejection email | Post-commit email path cannot run for an undelivered callback |
| Incident resolution event and email | Local callback processing and its notification cannot occur until the event is delivered |
| Native ServiceNow assignment and SLA notifications | Remain within ServiceNow; not inherently dependent on the tunnel |
| Mocked regression tests | No live tunnel required |

> [!WARNING]
> An ngrok HTTPS endpoint can forward requests beyond the intended callback
> paths. HTTPS does not replace application authentication or authorization.
> Before live testing, use only an authorized development PDI and restrict
> ingress at the tunnel/gateway to the required callback paths and methods
> wherever supported. If you cannot restrict the exposure, do not expose the
> unrestricted development application. Keep Swagger/debug routes and unrelated
> operations private, preserve webhook authentication, avoid logging real secrets
> or personal data, and close the tunnel after the demonstration. Do not use
> production incident data or credentials in this lab setup.

A deployed backend that already provides a secured HTTPS callback endpoint
does not need ngrok. The tunnel is development infrastructure, not an
application dependency or a substitute for deployment security.

### End-to-end validation checklist

1. Inspect startup logs and the available health endpoints in Swagger.
2. Register an authorized development user, verify email, complete access approval/mapping and obtain a JWT access token through the OAuth2 password-form endpoint.
   For manual approvals, verify both successful approval/provisioning and rejection scenarios, including their post-commit Resend notifications. Use a controlled test recipient.
3. Submit a harmless incident issue in the PDI and verify its caller, routing and source.
4. Prepare eligible resolved/closed lab incidents with documented cause and mitigation.
5. Run read-only Problem analysis before submitting any candidate.
6. Verify a distinct reviewer is authorized; inspect evidence and potential duplicate review.
7. Execute only the approved candidate; verify Problem number, links, routing and repeat behavior.
8. Inspect the native ServiceNow record and confirm ownership and the
   evidence before progressing its lifecycle.

A healthy backend does not by itself prove that the downstream ServiceNow
integration, AI provider or email workflow is correctly configured.
Inspect each relevant workflow independently.

See [Workflows](WORKFLOWS.md) and [API Reference](API_REFERENCE.md) for the actual sequence.

---

## Troubleshooting

| Symptom | First checks |
| --- | --- |
| Could not import application | Correct repository directory, virtual environment, pinned install and Python version |
| Frontend does not start | Node.js 20 or newer, repository root, and whether port 5177 is already occupied |
| Frontend reports API offline | FastAPI running on port 8000, OpenAPI enabled, correct BACKEND_URL if overridden; reload OpenAPI in Settings |
| Database connection refused | PostgreSQL running, host/port, credentials and database existence |
| Missing database relation | Alembic target database and head revision |
| Gemini provider initialization or request error | Key validity, model availability, quotas and allowed processing policy; examine fallback logs |
| Ollama model not found | Ollama running, exact configured name and `ollama list` |
| ServiceNow 401/403 | Integration account, credentials, ACLs, scoped resource access and instance URL |
| Problem access forbidden | Explicit instance authorization, platform allowlists, active/verified/mapped and approved users; no self-review |
| No recurring patterns | Source marker, state, lookback timestamps, threshold, close-note evidence and actual detector selection |
| Candidate requires review or reconciliation | Inspect stored state and current evidence; never reset statuses to force creation |
| Email not delivered | Sender verification, test recipient routing, provider credentials and service logs |
| PDI callback cannot reach local backend | FastAPI and ngrok both running, forwarding port matches FastAPI, current HTTPS target and correct callback path/method; check both systems' logs |
| ngrok not authenticated | Verify the local agent installation and configure your own valid authtoken using the official setup instructions |
| Callback returns unauthorized/forbidden | Verify the configured webhook authentication and exact expected header; do not disable authentication |
| Callback returns not found | Verify the mounted API path and PDI target in Swagger/OpenAPI; do not assume a resolution path |
| Tunnel URL changed | Update all affected PDI callback targets with the current authorized HTTPS base URL |
| TestClient deprecation warning | Known validation warning; evaluate dependency upgrades separately |

Do not resolve permission failures by assigning administrative roles
wholesale, weakening authentication, or switching the application to
production credentials.

## Setup completion checklist

- [ ] Python virtual environment and pinned dependencies validated.
- [ ] Local `.env` configured and excluded from Git.
- [ ] Development and test databases separated; migrations at head.
- [ ] Configured AI providers and model names verified.
- [ ] Companion ServiceNow integration and callback permissions configured.
- [ ] For live local PDI tests, the authorized HTTPS tunnel is active, the callback URLs and webhook authentication match, and ingress is appropriately restricted.
- [ ] Application started and local API documentation accessible.
- [ ] If using the frontend, Node.js available, workspace running and OpenAPI/health check successful.
- [ ] Live development workflows verified only against authorized records.

Continue to the architecture chapter to understand how these components
are organized and how data moves through the platform.

---

<p align="center">
  <a href="../README.md"><img src="https://img.shields.io/badge/Home-475569?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Im0zIDEwIDktNyA5IDcgTTUgOXYxMmgxNFY5IE0xMCAyMXYtN2g0djciLz48L3N2Zz4%3D&amp;logoColor=white" height="28" alt="Home"></a>
  &nbsp;
  <a href="ARCHITECTURE.md"><img src="https://img.shields.io/badge/Next%3A%20Architecture-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik00IDEyaDE1IE0xMyA2bDYgNi02IDYiLz48L3N2Zz4%3D&amp;logoColor=white" height="28" alt="Next: Architecture"></a>
</p>

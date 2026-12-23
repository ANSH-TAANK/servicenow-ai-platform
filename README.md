# ServiceNow AI Platform

**AI-assisted ITSM automation, enterprise identity management, and evidence-driven Problem Management using FastAPI and ServiceNow.**

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Persistence-4169E1?logo=postgresql&logoColor=white)
![Gemini](https://img.shields.io/badge/AI-Gemini%20%7C%20Ollama-4285F4)
![ServiceNow](https://img.shields.io/badge/ITSM-ServiceNow-62D84E)
![License](https://img.shields.io/badge/License-MIT-yellow)

## Documentation navigator

Explore the platform in order, from local setup to architecture, workflows, AI evaluation and engineering decisions. Each chapter is designed as a standalone technical guide.

| Chapter | What you will learn |
| --- | --- |
| [![01 Setup](https://img.shields.io/badge/01-Setup_Guide-2563EB?style=for-the-badge)](docs/SETUP_GUIDE.md) | Environment, PostgreSQL, AI models, ServiceNow prerequisites and running the backend |
| [![02 Architecture](https://img.shields.io/badge/02-Architecture-2563EB?style=for-the-badge)](docs/ARCHITECTURE.md) | Layers, dependency injection, providers, repositories and code organization |
| [![03 Workflows](https://img.shields.io/badge/03-Workflows-2563EB?style=for-the-badge)](docs/WORKFLOWS.md) | Identity, incident creation, notifications, Problem Management and human approval |
| [![04 API Reference](https://img.shields.io/badge/04-API_Reference-2563EB?style=for-the-badge)](docs/API_REFERENCE.md) | Endpoint contracts, authentication and request/response examples |
| [![05 AI Evaluation](https://img.shields.io/badge/05-AI_Evaluation-2563EB?style=for-the-badge)](docs/AI_EVALUATION.md) | Classification, embeddings, causal detection, RCA and calibrated evaluation |
| [![06 Testing](https://img.shields.io/badge/06-Testing-2563EB?style=for-the-badge)](docs/TESTING.md) | Regression tests, test isolation, recovery scenarios and PDI validation |
| [![07 Design Decisions](https://img.shields.io/badge/07-Design_Decisions-2563EB?style=for-the-badge)](docs/DESIGN_DECISIONS.md) | Engineering trade-offs, failure handling, security and known limitations |

> Start with the Setup Guide and use the Previous / Next buttons in every chapter to follow the complete technical documentation.

## Overview

ServiceNow AI Platform is a Python backend that converts natural-language IT issues into structured ServiceNow incidents, manages enterprise access, and identifies recurring failures from historical incident evidence.

Rather than replacing ServiceNow or allowing an AI model to perform unrestricted writes, the platform combines AI recommendations with deterministic validation, authorization, human approval, and native ServiceNow workflows.

ServiceNow remains the system of record for ITSM tasks. PostgreSQL stores platform identity, approval, verification, and problem-execution state.

- [Features](#features)
- [Architecture](#architecture)
- [AI orchestration](#ai-orchestration)
- [Problem Management workflow](#problem-management-workflow)
- [Verified demonstration](#verified-demonstration)
- [API reference](#api-reference)
- [Getting started](#getting-started)
- [Testing](#testing)
- [Scope and limitations](#scope-and-limitations)

## Features

| Module | Capabilities |
| --- | --- |
| AI incident intake | Structured short description, description, category, subcategory, assignment group, impact and urgency from natural-language issues |
| Resilient AI execution | Gemini, local Ollama, and deterministic rule-engine fallback for incident classification |
| Incident routing | Validated assignment groups, safe single-member auto-assignment, native priority calculation and SLA integration |
| Authentication | JWT access and refresh tokens, password hashing, email verification and account-access checks |
| Enterprise identity | ServiceNow user lookup and identity mapping; automatic access for eligible existing users and manual approval/provisioning for others |
| Notifications | Transactional email through Resend; native ServiceNow assignment and SLA notifications |
| Incident resolution | Resolution-event integration and associated notification workflow |
| Recurring problem detection | Historical resolved/closed incident analysis, lexical and semantic similarity, and optional causal detection |
| Root cause analysis (RCA) | Evidence-based cause notes, workaround and proposed permanent remediation |
| Duplicate prevention | Comparison against existing problems, potential duplicate review and execution correlation identifiers |
| Candidate governance | Authorized submission, separate review, snapshot digest verification, approval/rejection and evidence revalidation |
| Problem execution | Native Problem creation/recovery, checkpointed incident linking, RCA-based assignment and verified routing results |
| Analytics | Companion ServiceNow application dashboards for access requests, provisioning reliability, decision latency and workflow trends |

## Architecture

The backend uses a modular, Clean Architecture-inspired structure with explicit API, application, domain, and infrastructure layers. Dependency injection, provider abstractions, repositories and dedicated integration services help keep business workflows separate from external communication details.

```mermaid
flowchart LR
    User["API client / Swagger UI"] --> API["FastAPI routes"]
    SN["ServiceNow / companion app"] -->|"Callbacks"| API
    API --> Access["Authentication & authorization"]
    Access --> App["Application services"]
    App --> Domain["Domain models & validation"]
    App --> AI["AI providers"]
    App --> Repo["Database repositories"]
    App --> Integration["ServiceNow client"]
    App --> Mail["Email service"]
    AI --> Gemini["Gemini"]
    AI --> Ollama["Ollama"]
    AI --> Rules["Rule engine"]
    Repo --> DB[("PostgreSQL")]
    Integration --> SN
    Mail --> Resend["Resend"]
```

### Technology stack

| Layer | Technology |
| --- | --- |
| API and validation | Python 3.11, FastAPI, Uvicorn, Pydantic |
| Persistence | PostgreSQL, SQLAlchemy async, Alembic |
| Generative AI | Google Gemini; Ollama with a local generation model |
| Embeddings | Ollama with `nomic-embed-text`; optional Gemini embeddings |
| ITSM integration | ServiceNow REST and scoped Scripted REST APIs, HTTPX |
| Identity and security | JWT, password hashing with pwdlib, email OTP, webhook authentication |
| Email | Resend |
| Companion ServiceNow application | ServiceNow SDK, React, TypeScript (separate application project) |
| Testing and API documentation | Pytest, pytest-asyncio, OpenAPI, Swagger UI, ReDoc |

### Repository structure

The tree below is a condensed view of the actual application, test and migration directories. Individual Python modules are grouped by responsibility.

```text
servicenow-ai-platform/
├── app/
│   ├── api/
│   │   ├── dependencies/        # Service construction and access checks
│   │   └── v1/
│   │       └── endpoints/       # Versioned REST operations
│   ├── application/
│   │   ├── ai/                  # AI orchestration
│   │   ├── approval/            # Access approval and provisioning
│   │   ├── auth/                # Registration and authentication
│   │   ├── email/               # Email use cases
│   │   ├── identity/            # ServiceNow identity mapping
│   │   ├── incident/            # Creation and resolution workflows
│   │   │   └── mappers/
│   │   └── problem/             # Analysis, evidence, review and execution
│   ├── core/
│   │   └── security/            # JWT, password and OTP utilities
│   ├── domain/
│   │   ├── enums/
│   │   ├── incident/
│   │   ├── problem/
│   │   └── verification/
│   ├── exceptions/              # Error types and handlers
│   ├── infrastructure/
│   │   ├── ai/
│   │   │   └── providers/       # Gemini, Ollama and rule-based providers
│   │   ├── database/
│   │   │   ├── models/
│   │   │   └── repositories/
│   │   ├── email/
│   │   │   ├── providers/
│   │   │   └── templates/
│   │   └── servicenow/          # REST client, routing, read/write and linking
│   ├── schemas/                 # Shared API schemas
│   ├── tests/                   # Existing application-local tests
│   └── main.py
├── alembic/
│   └── versions/                # Ordered database schema revisions
├── tests/                       # Main regression suite and calibration scripts
├── docs/                        # Technical documentation and navigation
├── .env.example
├── requirements.txt
├── pytest.ini
└── README.md
```

### Key implementation entry points

| Responsibility | Source |
| --- | --- |
| Application entry and versioned routes | [app/main.py](app/main.py), [app/api/v1/router.py](app/api/v1/router.py) |
| Authentication and identity | [auth/service.py](app/application/auth/service.py), [identity/service.py](app/application/identity/service.py) |
| Enterprise approvals | [approval/service.py](app/application/approval/service.py) |
| Incident creation and resolution | [incident/service.py](app/application/incident/service.py), [resolution_service.py](app/application/incident/resolution_service.py) |
| AI provider orchestration | [orchestrator.py](app/application/ai/orchestrator.py), [factory.py](app/infrastructure/ai/factory.py) |
| Problem detection and RCA | [problem/service.py](app/application/problem/service.py), [rca_orchestrator.py](app/application/problem/rca_orchestrator.py) |
| Candidate governance | [candidate_approval_service.py](app/application/problem/candidate_approval_service.py), [snapshot_codec.py](app/application/problem/snapshot_codec.py) |
| Problem execution and routing | [execution_service.py](app/application/problem/execution_service.py), [routing_service.py](app/application/problem/routing_service.py) |
| ServiceNow communication | [client.py](app/infrastructure/servicenow/client.py), [problem_write_service.py](app/infrastructure/servicenow/problem_write_service.py), [incident_link_service.py](app/infrastructure/servicenow/incident_link_service.py) |
| Candidate persistence | [problem_candidate.py (model)](app/infrastructure/database/models/problem_candidate.py), [problem_candidate.py (repository)](app/infrastructure/database/repositories/problem_candidate.py) |
| Regression tests | [tests/](tests/) |

### Access and incident lifecycle

1. A user registers and verifies their email address.
2. The platform checks their identity against the configured ServiceNow instance.
3. Eligible existing ServiceNow users can be mapped automatically; others submit an enterprise access request for review and provisioning.
4. Protected incident operations require a verified and approved user with a valid ServiceNow identity.
5. The AI provider suggests classification and severity. The application validates routing and creates the incident in ServiceNow with the mapped caller.
6. Native ServiceNow workflows handle task ownership, prioritization, SLA tracking and agent activity. Resolution events can be processed by the backend.

The companion approval application exposes operational dashboards, request review and analytics such as median/P95 decision time, callback and provisioning failures, oldest pending request, and lifecycle conversion. This repository contains the Python backend, not the companion frontend.

## AI orchestration

### Incident classification

```mermaid
flowchart TD
    Input["Natural-language issue"] --> G["Gemini"]
    G -->|"Failure"| O["Ollama"]
    O -->|"Failure"| R["Deterministic rules"]
    G -->|"Valid prediction"| V["Structured prediction validation"]
    O -->|"Valid prediction"| V
    R --> V
    V --> S["ServiceNow routing and incident creation"]
```

AI providers recommend values; the application and ServiceNow enforce valid assignment and task data. Auto-assignment to an individual is conservative: a group with an eligible unique active member can be assigned directly, while ambiguous membership requires a separate assignment policy.

### Historical analysis and RCA

Problem detection and RCA are related but separate operations:

- Historical analysis retrieves eligible platform-created incidents that are resolved or closed.
- The standard detection path combines lexical and semantic similarity when embeddings are available.
- Optional causal detection evaluates documented root-cause evidence rather than relying exclusively on similar symptoms.
- RCA produces a structured cause, supporting evidence, workaround and proposed remediation.
- Existing Problem records are checked for potential duplication before execution.
- Routing uses the documented root cause and the supporting incidents' severity, rather than choosing a team solely by majority assignment group.

The causal-detection feature is configurable and disabled by default in the template. When enabled, the current FastAPI dependency selects Gemini causal detection with Ollama causal fallback disabled. Local causal-provider and multi-view similarity implementations also exist for evaluation; they are not assumed to be active in the normal runtime path.

## Problem Management workflow

Recurring tickets can have different descriptions, categories and assignment groups while sharing the same technical failure. The platform is designed to turn that evidence into a reviewable Problem candidate, not to automatically declare a verified infrastructure fix.

```mermaid
flowchart TD
    H["Eligible historical incidents"] --> D["Detect recurring pattern"]
    D --> RCA["Generate evidence-based RCA"]
    RCA --> Dup["Check existing Problems"]
    Dup --> Preview["Read-only analysis / candidate preview"]
    Preview --> Submit["Authorized candidate submission"]
    Submit --> Review["Independent authorized review"]
    Review -->|"Reject"| Stop["No Problem creation"]
    Review -->|"Approve snapshot"| Verify["Revalidate snapshot and current evidence"]
    Verify --> Execute["Create or recover native ServiceNow Problem"]
    Execute --> Link["Link supporting incidents with checkpoints"]
    Link --> Route["Validate assignment and severity; verify routing"]
    Route --> Human["Human-managed Problem lifecycle in ServiceNow"]
```

### Execution safeguards

- Analysis is read-only with respect to ServiceNow.
- Candidate approvals are bound to a snapshot digest; stale or changed evidence must not silently execute as originally approved.
- Submitters and reviewers are authorized explicitly, with separation of duties.
- Creation uses a correlation identifier and persists execution state to prevent ordinary repeated requests from creating duplicate Problems.
- Uncertain creation results are reconciled by locating and verifying an existing record, rather than blindly issuing another create.
- Incident links use persisted checkpoints and validation to support recovery from partial failure.
- Routing validates the target Problem, supporting evidence, category, group and assignee; it avoids overwriting independently assigned ownership and verifies remote updates.

A completed candidate execution means the creation/linking workflow completed, not that the underlying technical problem is resolved. Assignment has a separate result. Native Problem confirmation, investigation, fix, resolution and closure remain human-managed.

## Verified demonstration

A ServiceNow Personal Developer Instance (PDI) demonstration exercised the workflow using five historical resolved incidents with a common documented DNS failure after an inventory-service endpoint migration.

| Observation | Verified result |
| --- | --- |
| Problem | `PRB0040003` |
| Supporting evidence | `INC0010071`–`INC0010075` |
| Common documented cause | Stale DNS resolver cache retained retired endpoint addresses |
| Temporary workaround | Flush or refresh affected worker-node DNS caches |
| Proposed permanent remediation | Review DNS TTL before migrations and automate cache invalidation |
| Incident association | All five supporting incidents linked |
| Routing | Network Support; unique active group member assigned |
| Classification | Network; impact 2, urgency 2, priority 3 |
| Repeat execution | Same Problem returned; routing reported `already_assigned` |
| Agent handoff | Native assignment notification received; record accessible in Service Operations Workspace |
| Lifecycle | New → Assess → Root Cause Analysis → Fix in Progress → Resolved → Closed |

The native record contained cause notes, workaround, fix recommendations and an activity history of the human review and transitions.

**Demonstration boundary:** This was a PDI workflow simulation. No actual DNS infrastructure change or production remediation validation was performed.

## API reference

The REST API is versioned under `/api/v1`. Swagger UI and the generated OpenAPI document provide the authoritative schemas.

| Route group | Purpose |
| --- | --- |
| `/api/v1/auth` | Account registration, authentication, verification and access requests |
| `/api/v1/approval` | Enterprise access approval operations |
| `/api/v1/identity` | Platform and ServiceNow identity operations |
| `/api/v1/verification` | Email verification |
| `/api/v1/incidents` | Protected incident operations |
| `/api/v1/ai` | AI predictions and related operations |
| `/api/v1/problems` | Analysis, candidate review, execution and reconciliation |
| `/api/v1/health`, `/api/v1/system` | Health and system operations |

### Problem Management endpoints

All paths below are relative to `/api/v1/problems`.

| Method | Path | Purpose |
| --- | --- | --- |
| POST | `/analyze` | Read-only recurring incident analysis |
| POST | `/candidates/submit` | Submit a reviewable candidate |
| GET | `/candidates/pending` | List pending candidates |
| GET | `/candidates/{candidate_id}` | Retrieve candidate and evidence snapshot |
| POST | `/candidates/{candidate_id}/approve` | Approve the expected snapshot |
| POST | `/candidates/{candidate_id}/reject` | Reject the expected snapshot |
| POST | `/candidates/{candidate_id}/execute` | Execute an approved candidate |
| POST | `/candidates/{candidate_id}/reconcile` | Recover an uncertain creation outcome |

Example incident request to `POST /api/v1/incidents` with an authorized bearer token:

```json
{
  "issue": "Inventory synchronization requests are timing out after an endpoint migration."
}
```

Example read-only analysis request to `POST /api/v1/problems/analyze`:

```json
{
  "lookback_days": 90,
  "minimum_incidents": 5,
  "batch_size": 100
}
```

Use the Swagger schemas for the remaining review and execution operations. Submission and approval persist platform state, and execution can write to ServiceNow; test only against an authorized instance and approved candidate.

## Getting started

### Prerequisites

- Python 3.11 and Git
- A running PostgreSQL server
- A ServiceNow PDI or another explicitly authorized instance with the required tables, permissions, scoped REST integration, source tracking and callback configuration
- Google Gemini credentials if using Gemini
- Ollama and the configured local models if using local inference or embeddings
- Resend credentials and an authorized sender if testing email delivery

Cloning this backend does not provision the companion ServiceNow application or configure the PDI.

### 1. Clone and install

```powershell
git clone https://github.com/ANSH-TAANK/servicenow-ai-platform.git
cd servicenow-ai-platform
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip check
```

On macOS/Linux, activate the environment using `source venv/bin/activate`.

### 2. Configure the environment

Copy the template only if a local configuration does not already exist:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Fill in the environment values using [`.env.example`](.env.example) as the reference.

| Configuration | Important variables |
| --- | --- |
| PostgreSQL | `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USERNAME`, `DB_PASSWORD` |
| ServiceNow | `SERVICENOW_URL`, `SERVICENOW_USERNAME`, `SERVICENOW_PASSWORD` |
| AI | `DEFAULT_AI_PROVIDER`, `GEMINI_API_KEY`, `GEMINI_MODEL`, `OLLAMA_BASE_URL`, `OLLAMA_MODEL` |
| Semantic analysis | `EMBEDDING_ENABLED`, `OLLAMA_EMBEDDING_MODEL`, optional Gemini embedding configuration |
| RCA and causal detection | `GEMINI_RCA_ENABLED`, `PROBLEM_CAUSAL_DETECTION_ENABLED` |
| Security | `ACCESS_TOKEN_SECRET`, `REFRESH_TOKEN_SECRET`, `WEBHOOK_API_KEY` |
| Problem authorization | `PROBLEM_AUTHORIZED_INSTANCE_URL`, `PROBLEM_SUBMITTER_USER_IDS`, `PROBLEM_REVIEWER_USER_IDS` |
| Email | `RESEND_API_KEY`, sender configuration, `EMAIL_TEST_MODE`, `EMAIL_TEST_RECIPIENT` |

Use distinct strong random token secrets, actual authorized platform user IDs, and development-only email recipients as appropriate. Start with optional cloud analysis features disabled unless the incident data is approved for that processing.

Never commit the real `.env` file, API keys, database passwords, JWT secrets or ServiceNow credentials.

### 3. Prepare local AI models (if enabled)

```powershell
ollama pull qwen2.5:3b
ollama pull nomic-embed-text
```

Ensure Ollama is running and that the configured model names match your installed models.

### 4. Set up PostgreSQL

Create an empty database named `servicenow_ai_platform` (or the name specified in your local configuration) and grant the configured database user appropriate access.

```powershell
python -m alembic upgrade head
python -m alembic current
python -m alembic heads
```

### 5. Run the backend

```powershell
python -m uvicorn app.main:app --reload
```

| Resource | Local URL |
| --- | --- |
| Swagger UI | http://127.0.0.1:8000/docs |
| ReDoc | http://127.0.0.1:8000/redoc |
| OpenAPI schema | http://127.0.0.1:8000/openapi.json |

Use Swagger to register, verify and authenticate a user, complete the configured enterprise access flow, and exercise the authorized APIs.

## Testing

Run the regression suite in an isolated test environment with a dedicated test database and mocked external services as appropriate. Never point destructive tests at a production database or ServiceNow instance.

```powershell
python -m pytest tests -q
```

Focused Problem routing test suite:

```powershell
python -m pytest tests/test_problem_routing_service.py -v
```

### Validation snapshot — 23 December 2026

| Check | Result |
| --- | --- |
| Full regression suite | 1,559 passed |
| Pytest subtests | 117 passed |
| Problem routing suite | 35 passed (included in full suite) |
| Database migration state | `5ad72112d5e6` (head) |
| Dependency consistency | `pip check`: no broken requirements |
| Requirements pins | Matched the validated local environment |

One Starlette/httpx TestClient deprecation warning remained. The tests and PDI demonstration validate the exercised behavior; they are not a production-readiness certification or an AI-accuracy percentage. A clean installation on an independent machine has not been established by this validation snapshot.

## Scope and limitations

- The tested incident classification fallback is distinct from experimental causal detection; not every AI pipeline has the same runtime fallback behavior.
- The multi-view similarity calibration implementation is experimental and is not connected to the default analysis path.
- Model-generated RCA depends on the available incident evidence and must be reviewed by a qualified human.
- Automatic assignment does not implement workload-aware balancing among multiple group members.
- Cross-system recovery uses persisted state, evidence checks and read-back verification; ServiceNow and PostgreSQL do not share a single atomic transaction.
- Native Problem closure in the demonstrated PDI was simulated, not a verified infrastructure fix.
- Scheduled autonomous analysis, a production deployment, and additional account-recovery workflows are outside the verified milestone.

## Continue reading

The detailed guide sequence follows the chapters in the [documentation navigator](#documentation-navigator).

```text
docs/                            # Technical documentation
├── SETUP_GUIDE.md
├── ARCHITECTURE.md
├── WORKFLOWS.md
├── API_REFERENCE.md
├── AI_EVALUATION.md
├── TESTING.md
└── DESIGN_DECISIONS.md
```

[![Start reading](https://img.shields.io/badge/Start_Reading-01_Setup_Guide-2563EB?style=for-the-badge)](docs/SETUP_GUIDE.md)
[![Contents](https://img.shields.io/badge/Back_to-Contents-475569?style=for-the-badge)](#documentation-navigator)

## License and author

Distributed under the [MIT License](LICENSE).

Developed by **[Ansh Taank](https://github.com/ANSH-TAANK)**.

Repository: [ANSH-TAANK/servicenow-ai-platform](https://github.com/ANSH-TAANK/servicenow-ai-platform)

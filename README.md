[![CI](https://github.com/ANSH-TAANK/servicenow-ai-platform/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/ANSH-TAANK/servicenow-ai-platform/actions/workflows/ci.yml)

<h1 align="center">ServiceNow AI Platform</h1>

<p align="center">
  <strong>AI-Powered ITSM Automation & Intelligent Problem Management</strong>
</p>

<p align="center">
  An enterprise-oriented backend integrating artificial intelligence,
  ServiceNow ITSM, identity management, approval workflows,
  and evidence-driven root cause analysis.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python%203.11-3776AB?style=flat&amp;logo=python&amp;logoColor=white" height="30" alt="Python">
  &nbsp;
  <img src="https://img.shields.io/badge/FastAPI-007F73?style=flat&amp;logo=fastapi&amp;logoColor=white" height="30" alt="FastAPI">
  &nbsp;
  <img src="https://img.shields.io/badge/PostgreSQL-4169E1?style=flat&amp;logo=postgresql&amp;logoColor=white" height="30" alt="PostgreSQL">
  &nbsp;
  <img src="https://img.shields.io/badge/ServiceNow%20ITSM-247A3E?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxyZWN0IHg9IjMiIHk9IjQiIHdpZHRoPSIxOCIgaGVpZ2h0PSI3IiByeD0iMiIvPjxyZWN0IHg9IjMiIHk9IjEzIiB3aWR0aD0iMTgiIGhlaWdodD0iNyIgcng9IjIiLz48cGF0aCBkPSJNNyA3LjVoLjAxIE03IDE2LjVoLjAxIE0xMSA3LjVoNiBNMTEgMTYuNWg2Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="30" alt="ServiceNow">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Gemini-3867C8?style=flat&amp;logo=googlegemini&amp;logoColor=white" height="28" alt="Gemini">
  &nbsp;
  <img src="https://img.shields.io/badge/Ollama-374151?style=flat&amp;logo=ollama&amp;logoColor=white" height="28" alt="Ollama">
  &nbsp;
  <a href="docs/TESTING.md">
    <img src="https://img.shields.io/badge/1%2C619%20Tests%20Passed-15803D?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxjaXJjbGUgY3g9IjEyIiBjeT0iMTIiIHI9IjkiLz48cGF0aCBkPSJtOCAxMiAzIDMgNS02Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="28" alt="Tests">
  </a>
  &nbsp;
  <a href="docs/TESTING.md">
    <img src="https://img.shields.io/badge/147%20Subtests%20Passed-15803D?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxjaXJjbGUgY3g9IjEyIiBjeT0iMTIiIHI9IjkiLz48cGF0aCBkPSJtOCAxMiAzIDMgNS02Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="28" alt="Subtests">
  </a>
  &nbsp;
  <a href="LICENSE">
    <img src="https://img.shields.io/badge/MIT%20License-92400E?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik01IDNoMTBsNCA0djE0SDV6IE0xNCAzdjVoNSBNOCAxMmg4IE04IDE2aDgiLz48L3N2Zz4%3D&amp;logoColor=white" height="28" alt="MIT License">
  </a>
</p>

<p align="center">
  <sub>v0.3.1 regression snapshot: December 25, 2026</sub>
</p>

<p align="center">
  <a href="#overview"><img src="https://img.shields.io/badge/Overview-475569?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxyZWN0IHg9IjMiIHk9IjMiIHdpZHRoPSI3IiBoZWlnaHQ9IjciIHJ4PSIxIi8%2BPHJlY3QgeD0iMTQiIHk9IjMiIHdpZHRoPSI3IiBoZWlnaHQ9IjciIHJ4PSIxIi8%2BPHJlY3QgeD0iMyIgeT0iMTQiIHdpZHRoPSI3IiBoZWlnaHQ9IjciIHJ4PSIxIi8%2BPHJlY3QgeD0iMTQiIHk9IjE0IiB3aWR0aD0iNyIgaGVpZ2h0PSI3IiByeD0iMSIvPjwvc3ZnPg%3D%3D&amp;logoColor=white" height="24" alt="Overview"></a>
  &nbsp;
  <a href="#architecture"><img src="https://img.shields.io/badge/Architecture-475569?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Im0xMiAzIDkgNS05IDUtOS01IDktNXogTTMgMTJsOSA1IDktNSBNMyAxNmw5IDUgOS01Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="24" alt="Architecture"></a>
  &nbsp;
  <a href="#verified-demonstration"><img src="https://img.shields.io/badge/Demonstration-475569?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxyZWN0IHg9IjMiIHk9IjUiIHdpZHRoPSIxOCIgaGVpZ2h0PSIxMyIgcng9IjIiLz48cGF0aCBkPSJtMTAgOSA1IDMtNSAzeiBNOCAyMWg4Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="24" alt="Demonstration"></a>
  &nbsp;
  <a href="#getting-started"><img src="https://img.shields.io/badge/Getting%20Started-475569?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik00IDEyaDE1IE0xMyA2bDYgNi02IDYiLz48L3N2Zz4%3D&amp;logoColor=white" height="24" alt="Getting Started"></a>
</p>

---

## Explore the workflow

[![Animated end-to-end workflow of the ServiceNow AI ITSM Platform](docs/n8n/map.svg)](https://ansh-taank.github.io/servicenow-ai-platform/n8n/)

**[▶ Launch Interactive Workflow](https://ansh-taank.github.io/servicenow-ai-platform/n8n/)** · [Download HTML](https://github.com/ANSH-TAANK/servicenow-ai-platform/raw/refs/heads/main/docs/n8n/index.html) · [Download n8n Workflow](https://github.com/ANSH-TAANK/servicenow-ai-platform/raw/refs/heads/main/docs/n8n/ITSM-Canvas.json) · [Scenario Guide](docs/n8n/README.md)

Explore the platform's end-to-end architecture through an interactive, n8n-style animated workflow featuring **51 visual nodes, 100 technical steps, and 11 simulation scenarios**.

Trace authentication, access approvals, ServiceNow callbacks, AI provider fallback, Incident Management, Problem Management, root cause analysis, and email notifications. Select individual nodes to inspect their underlying modules, scripts, and responsibilities.

The interactive demo supports playback controls, scenario selection, zoom, pan, and automatic node tracking.

**No installation, credentials, or backend connection required.** The simulator uses sample data and never contacts a live ServiceNow instance.

---

## ServiceNow AI ITSM workspace

**Docker alternative:** Run the local workspace, FastAPI, PostgreSQL and optional ngrok together using the [Docker Compose setup](#docker-compose-optional).

Report an incident, investigate recurring problems or request access from one local workspace. The UI builds its forms from the running FastAPI server’s OpenAPI schema.

[![Local workspace with the service catalog and incident reporting actions](frontend/preview/home.png)](frontend/README.md)

**Try it locally.** Complete [Getting started](#getting-started) first. With Node.js 20 or newer, start the frontend in a separate terminal in the repository root. See [Run the complete workspace](#7-run-the-complete-workspace) for the three-terminal workflow.

```sh
node frontend/server.mjs
```

Open [the workspace](http://127.0.0.1:5177). Choose **Tools → System health** for a read-only check. The UI uses the local API on port 8000. Actions such as submitting an incident can change real records.

[Workspace guide](frontend/README.md) · [API explorer](frontend/preview/explorer.png) · [Request history](frontend/preview/history.png) · [Mobile view](frontend/preview/mobile.png)

---

## Documentation navigator

Explore the platform through seven interconnected technical guides,
from installation and architecture to AI evaluation, testing,
and engineering decisions.

| Chapter | What you will learn |
| :--- | :--- |
| <a href="docs/SETUP_GUIDE.md"><img src="https://img.shields.io/badge/01%20Setup%20Guide-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik02IDNoMTJ2MThINnogTTkgN2g2IE05IDExaDYgTTkgMTVoNCIvPjwvc3ZnPg%3D%3D&amp;logoColor=white" height="26" alt="01 Setup"></a> | Environment configuration, PostgreSQL, AI models, ServiceNow prerequisites and backend installation |
| <a href="docs/ARCHITECTURE.md"><img src="https://img.shields.io/badge/02%20Architecture-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Im0xMiAzIDkgNS05IDUtOS01IDktNXogTTMgMTJsOSA1IDktNSBNMyAxNmw5IDUgOS01Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="26" alt="02 Architecture"></a> | System layers, dependency injection, design patterns, providers and repositories |
| <a href="docs/WORKFLOWS.md"><img src="https://img.shields.io/badge/03%20Workflows-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxyZWN0IHg9IjMiIHk9IjMiIHdpZHRoPSI3IiBoZWlnaHQ9IjYiIHJ4PSIxIi8%2BPHJlY3QgeD0iMTQiIHk9IjE1IiB3aWR0aD0iNyIgaGVpZ2h0PSI2IiByeD0iMSIvPjxwYXRoIGQ9Ik0xMCA2aDd2NSBNNyA5djloNyBNMTQgMTFsMyAzIDMtMyIvPjwvc3ZnPg%3D%3D&amp;logoColor=white" height="26" alt="03 Workflows"></a> | Identity verification, enterprise approvals, incident management and Problem execution |
| <a href="docs/API_REFERENCE.md"><img src="https://img.shields.io/badge/04%20API%20Reference-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Im04IDYtNiA2IDYgNiBNMTYgNmw2IDYtNiA2IE0xNCA0bC00IDE2Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="26" alt="04 API Reference"></a> | REST endpoints, authentication, request contracts and response examples |
| <a href="docs/AI_EVALUATION.md"><img src="https://img.shields.io/badge/05%20AI%20Evaluation-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik00IDR2MTZoMTYgTTggMTZ2LTQgTTEyIDE2VjggTTE2IDE2di02IE0yMCAxNlY1Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="26" alt="05 AI Evaluation"></a> | AI classification, semantic similarity, causal detection, RCA and evaluation |
| <a href="docs/TESTING.md"><img src="https://img.shields.io/badge/06%20Testing-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxjaXJjbGUgY3g9IjEyIiBjeT0iMTIiIHI9IjkiLz48cGF0aCBkPSJtOCAxMiAzIDMgNS02Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="26" alt="06 Testing"></a> | Regression testing, database isolation, failure recovery and PDI validation |
| <a href="docs/DESIGN_DECISIONS.md"><img src="https://img.shields.io/badge/07%20Design%20Decisions-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik0xMiA1Yy0yLTItNi0yLTktMXYxNWMzLTEgNy0xIDkgMSAyLTIgNi0yIDktMVY0Yy0zLTEtNy0xLTkgMXYxNSIvPjwvc3ZnPg%3D%3D&amp;logoColor=white" height="26" alt="07 Design Decisions"></a> | Architectural trade-offs, security boundaries, reliability and known limitations |

> [!TIP]
> Start with the Setup Guide and follow the Previous, Home and Next
> navigation buttons available throughout the documentation.

---

## Overview

ServiceNow AI Platform is a modular Python backend designed to connect
artificial intelligence with enterprise IT Service Management (ITSM).

The platform converts natural-language IT issues into structured ServiceNow
incidents, manages enterprise identity and access, and identifies recurring
technical failures from historical incident evidence.

Its central design principle is that **AI recommends, deterministic business
logic validates, and authorized humans govern consequential operations.**

ServiceNow remains the authoritative system of record for ITSM activities,
while PostgreSQL stores platform identities, verification records, approval
decisions, revocable authentication sessions, rate-limit counters and Problem execution state.

### Platform at a glance

| Capability | Implementation |
| :--- | :--- |
| AI-assisted incident intake | Natural-language classification and severity recommendations |
| AI reliability | Gemini, Ollama and deterministic incident-classification fallback |
| Enterprise identity | Email verification, ServiceNow identity mapping and access approvals |
| Intelligent routing | 12 configured PDI assignment groups; validated group references and conservative agent assignment |
| Problem Management | Historical incident analysis, RCA, duplicate detection and governed execution |
| Failure recovery | Correlation identifiers, persisted execution state and linking checkpoints |
| Operational visibility | Native ServiceNow workflows, notifications and companion analytics |
| Validation | Automated regression tests and ServiceNow PDI workflow testing |

---

## Features

### Incident Management

- Natural-language issue classification.
- AI-generated short descriptions and detailed incident descriptions.
- Category, subcategory, impact and urgency recommendations.
- ServiceNow assignment-group validation across the 12 configured PDI groups; see the [group and manager directory](docs/SETUP_GUIDE.md#configured-assignment-groups-and-managers).
- Conservative individual assignment when group membership is unambiguous.
- Native ServiceNow priority calculation and SLA integration.
- Incident resolution-event integration and associated notifications.

### Enterprise Identity and Access

- Platform account registration and authentication.
- OAuth2 password-form token endpoint and Bearer authentication with JWT access and refresh tokens.
- Password hashing and email OTP verification with persistent failed-attempt and resend limits.
- Revocable JWT sessions, refresh-token rotation and replay detection, and logout.
- Persistent request throttling for sensitive operations and account-level login abuse protection.
- ServiceNow user identity mapping with constrained lookup input, unique active exact-email matching and ownership checks.
- Automatic access for eligible existing ServiceNow users.
- Authenticated, self-bound manual enterprise access requests and provisioning for other users.
- Protected operations requiring verified and authorized platform users.

### Problem Management and RCA

- Historical resolved and closed incident retrieval.
- Lexical and semantic incident similarity.
- Optional causal detection based on documented root-cause evidence.
- Structured root cause analysis with supporting incident evidence.
- Workaround and permanent remediation recommendations.
- Existing Problem duplicate detection and review.
- Authorized candidate submission and independent approval.
- Snapshot-bound approval and evidence revalidation.
- Problem creation, reconciliation and checkpointed incident association.
- Root-cause-based assignment and severity routing.

### Notifications and Analytics

- Transactional email through Resend: email verification, manual access approval/rejection, incident creation and incident resolution.
- Approval decision notifications are attempted after the committed webhook decision; email failure does not undo committed access state.
- Shared HTML email rendering escapes untrusted values in a single pass.
- Native ServiceNow assignment and SLA notifications.
- Approval and provisioning workflow monitoring.
- Median and P95 approval decision times.
- Callback and provisioning failure indicators.
- Pending request age and lifecycle conversion trends.

The analytics interface is part of the companion ServiceNow application,
which is maintained separately from this Python backend repository.

---

## Architecture

The platform follows a Clean Architecture-inspired design with explicit
API, application, domain and infrastructure responsibilities.

Dependency injection, provider abstractions, repository patterns and
dedicated integration services isolate business workflows from external
communication and persistence mechanisms.

```mermaid
flowchart TB
    Client["API Client / Swagger UI"]
    API["FastAPI API Layer"]
    Access["Authentication and Authorization"]
    Application["Application Services"]
    Domain["Domain Models and Business Validation"]

    AI["AI Provider Layer"]
    DB["Database Repositories"]
    SN["ServiceNow Integration"]
    Email["Email Integration"]

    Providers["Gemini / Ollama / Rule Engine"]
    Postgres[("PostgreSQL")]
    Platform["ServiceNow ITSM"]
    Resend["Resend"]

    Client --> API
    API --> Access
    Access --> Application
    Application --> Domain

    Application --> AI
    Application --> DB
    Application --> SN
    Application --> Email

    AI --> Providers
    DB --> Postgres
    SN --> Platform
    Email --> Resend

    Platform -.->|"Authenticated callbacks via reachable HTTPS (ngrok in local PDI testing)"| API

    classDef api fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    classDef core fill:#E0E7FF,stroke:#6366F1,color:#312E81,stroke-width:2px
    classDef ai fill:#F3E8FF,stroke:#9333EA,color:#581C87,stroke-width:2px
    classDef data fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    classDef external fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px

    class Client,API,Access api
    class Application,Domain core
    class AI,Providers ai
    class DB,Postgres data
    class SN,Email,Platform,Resend external
```

### Architectural responsibilities

| Layer | Responsibility |
| :--- | :--- |
| API | HTTP endpoints, request validation, dependency injection and access checks |
| Application | Use cases, workflow orchestration and AI coordination |
| Domain | Business entities, enums, validation rules and domain constraints |
| Infrastructure | ServiceNow REST communication, AI providers, PostgreSQL and email delivery |
| Core | Configuration, security utilities, logging and application-wide services |

### Technology stack

| Component | Technologies |
| :--- | :--- |
| Language | Python 3.11 |
| Backend framework | FastAPI, Uvicorn |
| Validation | Pydantic |
| Database | PostgreSQL |
| ORM | SQLAlchemy Async |
| Schema migrations | Alembic |
| AI generation | Google Gemini, Ollama |
| Local generation model | Qwen 2.5 |
| Semantic embeddings | Ollama `nomic-embed-text`, optional Gemini embeddings |
| ITSM integration | ServiceNow REST APIs and scoped Scripted REST APIs |
| HTTP client | HTTPX |
| Authentication | OAuth2 password-form / Bearer scheme, JWT, pwdlib password hashing, email OTP |
| Email delivery | Resend |
| Companion application | ServiceNow SDK, React, TypeScript |
| Automated testing | Pytest, pytest-asyncio |
| API documentation | OpenAPI, Swagger UI, ReDoc |

<details>
<summary><strong>Explore repository structure</strong></summary>

<br>

```text
servicenow-ai-platform/
│
├── app/
│   ├── api/
│   │   ├── dependencies/
│   │   └── v1/
│   │       └── endpoints/
│   │
│   ├── application/
│   │   ├── ai/
│   │   ├── approval/
│   │   ├── auth/
│   │   │   ├── rate_limit.py
│   │   │   └── session_service.py
│   │   ├── email/
│   │   ├── identity/
│   │   ├── incident/
│   │   │   └── mappers/
│   │   └── problem/
│   │
│   ├── core/
│   │   └── security/
│   │
│   ├── domain/
│   │   ├── enums/
│   │   ├── incident/
│   │   ├── problem/
│   │   └── verification/
│   │
│   ├── exceptions/
│   │
│   ├── infrastructure/
│   │   ├── ai/
│   │   │   └── providers/
│   │   ├── database/
│   │   │   ├── models/             # Includes auth_session.py and rate_limit.py
│   │   │   └── repositories/       # Includes auth_session.py and rate_limit.py
│   │   ├── email/
│   │   │   ├── providers/
│   │   │   └── templates/
│   │   └── servicenow/
│   │
│   └── main.py
│
├── alembic/
│   └── versions/
│
├── tests/
│
├── docs/
│   ├── assets/
│   │   └── screenshots/
│   ├── SETUP_GUIDE.md
│   ├── ARCHITECTURE.md
│   ├── WORKFLOWS.md
│   ├── API_REFERENCE.md
│   ├── AI_EVALUATION.md
│   ├── TESTING.md
│   └── DESIGN_DECISIONS.md
│
├── .env.example
├── .gitignore
├── alembic.ini
├── pytest.ini
├── requirements.txt
├── LICENSE
└── README.md
```

This is a condensed representation of the application directories. The security update removed 28 zero-byte placeholder modules, preserving package markers and active implementations.
The detailed architecture guide explains individual module responsibilities.

</details>

<details>
<summary><strong>Explore key implementation entry points</strong></summary>

<br>

| Responsibility | Source |
| :--- | :--- |
| Application entry | [app/main.py](app/main.py) |
| API routing | [app/api/v1/router.py](app/api/v1/router.py) |
| Authentication | [auth/service.py](app/application/auth/service.py) |
| JWT session lifecycle | [session_service.py](app/application/auth/session_service.py) |
| Rate limiting | [rate_limit.py](app/application/auth/rate_limit.py) |
| Identity mapping | [identity/service.py](app/application/identity/service.py) |
| Enterprise approvals | [approval/service.py](app/application/approval/service.py) |
| Incident creation | [incident/service.py](app/application/incident/service.py) |
| Incident resolution | [resolution_service.py](app/application/incident/resolution_service.py) |
| AI orchestration | [orchestrator.py](app/application/ai/orchestrator.py) |
| AI provider construction | [factory.py](app/infrastructure/ai/factory.py) |
| Problem analysis | [problem/service.py](app/application/problem/service.py) |
| RCA orchestration | [rca_orchestrator.py](app/application/problem/rca_orchestrator.py) |
| Candidate approval | [candidate_approval_service.py](app/application/problem/candidate_approval_service.py) |
| Snapshot verification | [snapshot_codec.py](app/application/problem/snapshot_codec.py) |
| Problem execution | [execution_service.py](app/application/problem/execution_service.py) |
| Problem routing | [routing_service.py](app/application/problem/routing_service.py) |
| ServiceNow REST client | [client.py](app/infrastructure/servicenow/client.py) |
| Problem record operations | [problem_write_service.py](app/infrastructure/servicenow/problem_write_service.py) |
| Incident association | [incident_link_service.py](app/infrastructure/servicenow/incident_link_service.py) |
| Candidate persistence model | [problem_candidate.py](app/infrastructure/database/models/problem_candidate.py) |
| Candidate repository | [problem_candidate.py](app/infrastructure/database/repositories/problem_candidate.py) |
| Regression tests | [tests/](tests/) |

</details>

<a href="docs/ARCHITECTURE.md"><img src="https://img.shields.io/badge/Explore%20Architecture-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Im0xMiAzIDkgNS05IDUtOS01IDktNXogTTMgMTJsOSA1IDktNSBNMyAxNmw5IDUgOS01Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="28" alt="Explore Architecture"></a>

---

## Access and incident lifecycle

A user must complete the configured identity and access workflow before
performing protected ServiceNow incident operations.

```mermaid
flowchart TB
    Register["Platform Registration"]
    Verify["Email Verification"]
    Identity["ServiceNow Identity Lookup"]
    Existing{"Eligible Existing User?"}

    Map["Map ServiceNow Identity"]
    Request["Login and submit own access request"]
    Review{"Authorized Review"}
    Provision["Provision ServiceNow Access"]
    Commit["Commit approved access"]
    RejectCommit["Commit rejection"]
    Notify["Attempt decision email"]
    Denied["Access Not Granted"]

    Access["Valid session and authorized enterprise access"]
    Issue["Natural-Language IT Issue"]
    Predict["AI Classification and Validation"]
    Incident["Native ServiceNow Incident"]

    Register --> Verify
    Verify --> Identity
    Identity --> Existing

    Existing -->|Yes| Map
    Existing -->|No| Request
    Request --> Review
    Review -->|Approved| Provision
    Review -->|Rejected| RejectCommit
    RejectCommit --> Denied
    RejectCommit -.-> Notify

    Provision --> Map
    Map -->|Manual approval| Commit
    Commit --> Access
    Commit -.-> Notify
    Map -->|Existing identity| Access
    Access --> Issue
    Issue --> Predict
    Predict --> Incident

    classDef process fill:#DBEAFE,stroke:#2563EB,color:#172554
    classDef decision fill:#FEF3C7,stroke:#D97706,color:#78350F
    classDef ai fill:#F3E8FF,stroke:#9333EA,color:#581C87
    classDef success fill:#D1FAE5,stroke:#059669,color:#064E3B
    classDef rejected fill:#FEE2E2,stroke:#DC2626,color:#7F1D1D

    class Register,Verify,Identity,Map,Request,Provision,Issue,Notify,Commit,RejectCommit process
    class Existing,Review decision
    class Predict ai
    class Access,Incident success
    class Denied rejected
```

The platform exposes the OAuth2 password-form token endpoint at `/api/v1/auth/token`; FastAPI's `OAuth2PasswordBearer` extracts JWT access tokens on protected requests. This is the platform's own authentication scheme, not federated SSO or a claim that outbound ServiceNow REST requests use OAuth. Enterprise authorization remains a separate gate.

Once an incident is created, ServiceNow remains responsible for native
task ownership, priority handling, SLA tracking and agent lifecycle
activities. Resolution events can be processed through backend integrations.

---

## AI orchestration

The platform separates AI recommendations from deterministic business
validation and ServiceNow record operations.

### Incident classification fallback

When Gemini is configured as the preferred provider, the incident
classification workflow can fall back to Ollama and deterministic rules.

```mermaid
flowchart TB
    Input["Natural-Language Issue"]

    Gemini["Google Gemini"]
    Ollama["Local Ollama"]
    Rules["Deterministic Rule Engine"]

    Validation["Structured Prediction Validation"]
    Routing["ServiceNow Routing Validation"]
    Result["Incident Creation Workflow"]

    Input --> Gemini

    Gemini -->|Valid prediction| Validation
    Gemini -->|Provider failure| Ollama

    Ollama -->|Valid prediction| Validation
    Ollama -->|Provider failure| Rules

    Rules --> Validation
    Validation --> Routing
    Routing --> Result

    classDef input fill:#DBEAFE,stroke:#2563EB,color:#172554
    classDef ai fill:#F3E8FF,stroke:#9333EA,color:#581C87
    classDef fallback fill:#FEF3C7,stroke:#D97706,color:#78350F
    classDef validation fill:#E0E7FF,stroke:#6366F1,color:#312E81
    classDef success fill:#D1FAE5,stroke:#059669,color:#064E3B

    class Input input
    class Gemini,Ollama ai
    class Rules fallback
    class Validation,Routing validation
    class Result success
```

AI providers suggest incident classification and severity.
The application validates these recommendations through configured
business rules and ServiceNow integrations.

Individual assignment is conservative. The current assignment resolver
auto-assigns when the group contains a unique eligible member and that
member is active. Ambiguous membership is not handled through arbitrary
user selection.

### Historical analysis and root cause analysis

Problem detection and RCA are distinct operations.

| Stage | Responsibility |
| :--- | :--- |
| Historical retrieval | Retrieve eligible platform-created resolved or closed incidents |
| Pattern detection | Identify recurring incident patterns using available similarity mechanisms |
| Causal detection | Optionally evaluate documented common root-cause evidence |
| RCA generation | Produce cause notes, supporting evidence, workaround and proposed remediation |
| Duplicate detection | Compare candidates with existing ServiceNow Problems |
| Routing | Use documented root cause and supporting incident severity to determine ownership |

The standard analysis path combines lexical and semantic similarity when
embeddings are available.

Optional causal detection is configurable and disabled by default in
the environment template. When enabled, the current FastAPI dependencies
select Gemini causal detection with Ollama causal fallback disabled.

Local causal-provider implementations and multi-view similarity
implementations are available for evaluation. They should not be assumed
to be active in the default runtime analysis path.

> [!NOTE]
> Incident classification fallback, historical similarity detection
> and causal RCA analysis are separate AI workflows with different
> runtime behavior and validation requirements.

<a href="docs/AI_EVALUATION.md"><img src="https://img.shields.io/badge/Explore%20AI%20Evaluation-7C3AED?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik00IDR2MTZoMTYgTTggMTZ2LTQgTTEyIDE2VjggTTE2IDE2di02IE0yMCAxNlY1Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="28" alt="Explore AI Evaluation"></a>

---

## Problem Management workflow

Recurring incidents can have different descriptions, categories and
assignment groups while sharing a common technical cause.

The platform transforms historical evidence into a reviewable candidate,
rather than allowing an AI model to create or close Problems without
governance.

### Phase A — Analysis and approval

```mermaid
flowchart TB
    History["Eligible Historical Incidents"]
    Detect["Recurring Pattern Detection"]
    RCA["Evidence-Based RCA"]
    Duplicate["Existing Problem Comparison"]
    Preview["Read-Only Candidate Preview"]
    Submit["Authorized Candidate Submission"]
    Review{"Independent Human Review"}

    Approved["Approved Snapshot"]
    Rejected["Rejected Candidate"]

    History --> Detect
    Detect --> RCA
    RCA --> Duplicate
    Duplicate --> Preview
    Preview --> Submit
    Submit --> Review

    Review -->|Approve| Approved
    Review -->|Reject| Rejected

    classDef source fill:#DBEAFE,stroke:#2563EB,color:#172554
    classDef intelligence fill:#F3E8FF,stroke:#9333EA,color:#581C87
    classDef governance fill:#FEF3C7,stroke:#D97706,color:#78350F
    classDef success fill:#D1FAE5,stroke:#059669,color:#064E3B
    classDef rejected fill:#FEE2E2,stroke:#DC2626,color:#7F1D1D

    class History source
    class Detect,RCA,Duplicate intelligence
    class Preview,Submit,Review governance
    class Approved success
    class Rejected rejected
```

During analysis, no ServiceNow Problem is created or updated.

Candidate submission and approval persist platform governance state.
Reviewer authorization, separation of duties and snapshot digests help
ensure that execution corresponds to the evidence actually reviewed.

### Phase B — Execution and recovery

```mermaid
flowchart TB
    Approved["Approved Candidate"]
    Validate["Revalidate Snapshot and Evidence"]
    Create["Create or Recover Native Problem"]
    Link["Link Supporting Incidents"]
    Route["Validate Assignment and Severity"]
    Result["Verified Execution Outcome"]
    Human["Human-Managed ServiceNow Lifecycle"]

    Approved --> Validate
    Validate --> Create
    Create --> Link
    Link --> Route
    Route --> Result
    Result --> Human

    classDef governance fill:#FEF3C7,stroke:#D97706,color:#78350F
    classDef execution fill:#DBEAFE,stroke:#2563EB,color:#172554
    classDef success fill:#D1FAE5,stroke:#059669,color:#064E3B

    class Approved,Validate governance
    class Create,Link,Route execution
    class Result,Human success
```

### Execution safeguards

| Safeguard | Engineering purpose |
| :--- | :--- |
| Read-only analysis | Prevent analysis from creating or modifying ServiceNow records |
| Authorized submission and review | Enforce explicit access policies and separation of duties |
| Snapshot digest | Bind review decisions to the approved evidence |
| Evidence revalidation | Detect missing, stale or changed incident records before execution |
| Correlation identifier | Associate repeated execution with the intended ServiceNow Problem |
| Creation reconciliation | Recover uncertain creation outcomes without blindly creating another Problem |
| Persisted linking checkpoints | Recover from partially completed incident association |
| Routing validation | Validate Problem identity, incident evidence, category, group and assignee |
| Remote read-back verification | Verify the outcome of remote operations |
| Existing ownership preservation | Avoid silently replacing independent assignments |

> [!IMPORTANT]
> A completed candidate execution means the Problem creation and
> incident-linking workflow completed. Assignment has a separate
> routing outcome. It does not mean the underlying infrastructure
> problem has been resolved.
>
> Native Problem confirmation, investigation, remediation, resolution
> and closure remain human-managed.

### Native ServiceNow lifecycle

```mermaid
flowchart LR
    New["New"]
    Assess["Assess"]
    RCA["Root Cause Analysis"]
    Fix["Fix in Progress"]
    Resolved["Resolved"]
    Closed["Closed"]

    New --> Assess
    Assess --> RCA
    RCA --> Fix
    Fix --> Resolved
    Resolved --> Closed

    classDef initial fill:#DBEAFE,stroke:#2563EB,color:#172554
    classDef active fill:#FEF3C7,stroke:#D97706,color:#78350F
    classDef complete fill:#D1FAE5,stroke:#059669,color:#064E3B

    class New,Assess initial
    class RCA,Fix active
    class Resolved,Closed complete
```

The diagram represents the successful lifecycle path exercised in the PDI
demonstration, not every available ServiceNow state or alternate transition.

<a href="docs/WORKFLOWS.md"><img src="https://img.shields.io/badge/Explore%20Workflows-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxyZWN0IHg9IjMiIHk9IjMiIHdpZHRoPSI3IiBoZWlnaHQ9IjYiIHJ4PSIxIi8%2BPHJlY3QgeD0iMTQiIHk9IjE1IiB3aWR0aD0iNyIgaGVpZ2h0PSI2IiByeD0iMSIvPjxwYXRoIGQ9Ik0xMCA2aDd2NSBNNyA5djloNyBNMTQgMTFsMyAzIDMtMyIvPjwvc3ZnPg%3D%3D&amp;logoColor=white" height="28" alt="Explore Workflows"></a>

---

## Verified demonstration

### Enterprise identity and approval management

The companion ServiceNow application provides
operational visibility into identity access requests,
approval decisions and user provisioning workflows.

<p align="center">
  <img src="docs/assets/screenshots/approval-dashboard.webp"
       width="95%"
       alt="Identity Management Dashboard">
</p>

<p align="center">
  <sub>Identity Management Dashboard — ServiceNow PDI</sub>
</p>

### Approval and provisioning analytics

The analytics interface provides configurable date ranges,
decision latency metrics, callback reliability,
provisioning outcomes and pending request monitoring.

<p align="center">
  <img src="docs/assets/screenshots/approval-analytics.webp"
       width="95%"
       alt="Approval and Provisioning Analytics">
</p>

<p align="center">
  <sub>Operational analytics — ServiceNow PDI demonstration</sub>
</p>

[Explore complete platform workflows](docs/WORKFLOWS.md)

### Transactional email notifications

The platform sends branded transactional emails through Resend. The 24 December
2026 PDI smoke test delivered approval and rejection messages, including the
request number, decision status and optional rejection reason. Incident intake
and resolution events also have dedicated templates.

<table align="center">
  <tr>
    <td align="center" valign="top"><a href="docs/assets/screenshots/access-approved-email.webp"><img src="docs/assets/screenshots/access-approved-email.webp" alt="Enterprise access approved" width="340"></a><br><sub>Enterprise access approved</sub></td>
    <td align="center" valign="top"><a href="docs/assets/screenshots/incident-created-email.webp"><img src="docs/assets/screenshots/incident-created-email.webp" alt="Incident creation confirmation" width="340"></a><br><sub>Incident creation confirmation</sub></td>
  </tr>
</table>

All five email examples, notification boundaries and callback behavior are
covered in [Workflows — Transactional email notifications](docs/WORKFLOWS.md#transactional-email-notifications).

### DNS-related recurring incident scenario

The Problem Management workflow was exercised in a ServiceNow
Personal Developer Instance using five historical resolved incidents.

Their common documented technical cause was stale local DNS resolver
caching on worker nodes following an inventory-service endpoint migration.

Although the supporting incidents belonged to different categories and
assignment groups, the platform identified Network Support as the
appropriate group based on the documented root cause.

| Observation | Verified result |
| :--- | :--- |
| ServiceNow Problem | `PRB0040003` |
| Supporting incidents | `INC0010071`–`INC0010075` |
| Incident association | All five supporting incidents linked |
| Common documented cause | Stale DNS resolver cache retained retired endpoint addresses |
| Temporary workaround | Flush or refresh affected worker-node DNS caches |
| Proposed remediation | Review DNS TTL before endpoint migrations and automate cache invalidation |
| Problem category | Network |
| Assignment group | Network Support |
| Individual assignment | Unique active group member |
| Impact | 2 — Medium |
| Urgency | 2 — Medium |
| Priority | 3 — Moderate |
| Repeat execution | Same Problem returned with `already_assigned` routing status |
| Agent handoff | Native assignment notification and record access in Service Operations Workspace |
| Final lifecycle state | Closed |

### Demonstrated result

```mermaid
flowchart TB
    I["5 Historical Resolved Incidents"]
    E["Common Documented DNS Cause"]
    P["PRB0040003"]
    A["Network Support"]
    S["Unique Active Group Member"]
    L["5 of 5 Incidents Linked"]
    C["Human-Managed Lifecycle Completed"]

    I --> E
    E --> P
    P --> A
    A --> S
    P --> L
    S --> C
    L --> C

    classDef evidence fill:#DBEAFE,stroke:#2563EB,color:#172554
    classDef intelligence fill:#F3E8FF,stroke:#9333EA,color:#581C87
    classDef result fill:#D1FAE5,stroke:#059669,color:#064E3B

    class I evidence
    class E intelligence
    class P,A,S,L,C result
```

The resulting native Problem record contained cause notes, a workaround,
proposed fix recommendations, assignment information, linked incidents
and an activity history of human review and state transitions.

### Native Problem record and root cause

<p align="center">
  <a href="docs/assets/screenshots/problem-assignment.webp"><img src="docs/assets/screenshots/problem-assignment.webp" alt="PRB0040003 — verified Network Support assignment and Closed state" width="760"></a><br><sub>PRB0040003 — verified Network Support assignment and Closed state</sub>
</p>

<p align="center">
  <a href="docs/assets/screenshots/problem-rca.webp"><img src="docs/assets/screenshots/problem-rca.webp" alt="Documented stale DNS cause and workaround" width="760"></a><br><sub>Documented stale DNS cause and workaround</sub>
</p>

The [full PDI evidence gallery](docs/WORKFLOWS.md#native-servicenow-evidence)
includes all five linked incidents, the work-note history, proposed fix notes
and audit information.

> [!IMPORTANT]
> This was a ServiceNow PDI workflow simulation.
> No actual DNS infrastructure deployment, production remediation
> or independent technical fix validation was performed.

---

## API reference

The platform exposes versioned REST APIs under `/api/v1`.

| Route group | Responsibility |
| :--- | :--- |
| `/api/v1/auth` | Registration, email verification/resend, login, refresh, logout and authenticated access requests |
| `/api/v1/servicenow/callback` | Authenticated manual enterprise access decision callback (confirm mounted route in OpenAPI) |
| `/api/v1/identity` | Platform and ServiceNow identity operations |
| `/api/v1/incidents` | Protected incident operations |
| `/api/v1/problems` | Analysis, candidate review, Problem execution and reconciliation |
| `/api/v1/health` | Health monitoring |
| Incident resolution callback | Native resolution-event integration; see deployed OpenAPI |

<details>
<summary><strong>Explore Problem Management endpoints</strong></summary>

<br>

All paths below are relative to `/api/v1/problems`.

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `POST` | `/analyze` | Read-only recurring incident analysis |
| `POST` | `/candidates/submit` | Submit a reviewable candidate |
| `GET` | `/candidates/pending` | List pending candidates |
| `GET` | `/candidates/{candidate_id}` | Retrieve a candidate and evidence snapshot |
| `POST` | `/candidates/{candidate_id}/approve` | Approve the expected snapshot |
| `POST` | `/candidates/{candidate_id}/reject` | Reject the expected snapshot |
| `POST` | `/candidates/{candidate_id}/execute` | Execute an approved candidate |
| `POST` | `/candidates/{candidate_id}/reconcile` | Recover an uncertain creation outcome |

</details>

### Example: AI-assisted incident creation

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

### Example: Read-only Problem analysis

```http
POST /api/v1/problems/analyze
Authorization: Bearer <access_token>
Content-Type: application/json
```

```json
{
  "lookback_days": 90,
  "minimum_incidents": 5,
  "batch_size": 100
}
```

The generated OpenAPI schema and Swagger UI provide the authoritative
request and response contracts.

Submission and approval persist platform state. Execution can write to
ServiceNow and must only be exercised against an authorized instance
and an approved candidate.

<a href="docs/API_REFERENCE.md"><img src="https://img.shields.io/badge/Explore%20API%20Reference-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Im04IDYtNiA2IDYgNiBNMTYgNmw2IDYtNiA2IE0xNCA0bC00IDE2Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="28" alt="Explore API Reference"></a>

---

## Getting started

### Prerequisites

| Requirement | Purpose |
| :--- | :--- |
| Python 3.11 | Backend runtime |
| Node.js 20 or newer | Local ITSM frontend; no npm packages required |
| Git | Repository management |
| PostgreSQL | Application persistence |
| Authorized ServiceNow instance | ITSM integration |
| ngrok or an authorized HTTPS endpoint | Required for live PDI-to-backend callbacks when the backend is local and not otherwise reachable |
| Google Gemini credentials | Cloud AI generation when configured |
| Ollama | Local AI generation and embeddings when enabled |
| Resend credentials | Transactional email delivery when configured |

The ServiceNow instance must have the required tables, permissions,
scoped REST integrations, source tracking and callback configuration.

Cloning this repository does not automatically provision the companion
ServiceNow application or configure a PDI.

### ServiceNow application installation

The companion ServiceNow application is available as a downloadable
installation package.

[Download ServiceNow Installation Package](https://github.com/ANSH-TAANK/servicenow-ai-platform/releases/tag/servicenow-preview-2026-12-31)

The package includes:

- ServiceNow Application Update Set
- Global custom field configuration
- Synthetic demo users and assignment groups
- Sample approvals, incidents, and problem records
- Installation and configuration documentation

Download and extract the ZIP package, then follow
`docs/INSTALLATION.md` to configure your ServiceNow instance.

The installation package is currently available as a preview.

### 1. Clone and install

```powershell
git clone https://github.com/ANSH-TAANK/servicenow-ai-platform.git

cd servicenow-ai-platform

python -m venv venv

.\venv\Scripts\Activate.ps1

python -m pip install -r requirements-dev.txt

python -m pip check
```

For macOS or Linux:

```bash
source venv/bin/activate
```

### 2. Configure environment variables

On Windows PowerShell:

```powershell
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
}
```

Configure the environment using [`.env.example`](.env.example)
as the reference.

<details>
<summary><strong>View important configuration groups</strong></summary>

<br>

| Configuration | Environment variables |
| :--- | :--- |
| PostgreSQL | `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USERNAME`, `DB_PASSWORD` |
| ServiceNow | `SERVICENOW_URL`, `SERVICENOW_USERNAME`, `SERVICENOW_PASSWORD` |
| AI provider | `DEFAULT_AI_PROVIDER` |
| Gemini | `GEMINI_API_KEY`, `GEMINI_MODEL` |
| Ollama | `OLLAMA_BASE_URL`, `OLLAMA_MODEL` |
| Semantic embeddings | `EMBEDDING_ENABLED`, `OLLAMA_EMBEDDING_MODEL`, optional Gemini embedding settings |
| RCA | `GEMINI_RCA_ENABLED` |
| Causal detection | `PROBLEM_CAUSAL_DETECTION_ENABLED` |
| Authentication | `ACCESS_TOKEN_SECRET`, `REFRESH_TOKEN_SECRET` |
| Webhook security | `WEBHOOK_API_KEY` |
| Problem authorization | `PROBLEM_AUTHORIZED_INSTANCE_URL`, `PROBLEM_SUBMITTER_USER_IDS`, `PROBLEM_REVIEWER_USER_IDS` |
| Email delivery | `RESEND_API_KEY`, sender configuration, `EMAIL_TEST_MODE`, `EMAIL_TEST_RECIPIENT` |

</details>

> [!WARNING]
> Never commit actual `.env` files, passwords, API keys, JWT secrets
> or ServiceNow credentials.
>
> Use distinct strong random token secrets, explicitly authorized
> platform user IDs and appropriate development-only email recipients.
> Enable optional cloud analysis only when the incident data is
> approved for external processing.

### 3. Prepare local AI models

If Ollama generation or local embeddings are enabled:

```powershell
ollama pull qwen2.5:3b

ollama pull nomic-embed-text
```

Ensure Ollama is running and that the installed models match
the configured environment settings.

### 4. Prepare PostgreSQL

Create an empty PostgreSQL database with the name specified in `.env`
and grant the configured database user the required access.

Apply and verify database migrations:

```powershell
python -m alembic upgrade head

python -m alembic current

python -m alembic heads
```

### 5. Start the application

For local-only development:

```powershell
python -m uvicorn app.main:app --reload
```

For live PDI callback testing, run FastAPI without reload and keep the server
on its loopback interface:

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

| Resource | Local address |
| :--- | :--- |
| Swagger UI | http://127.0.0.1:8000/docs |
| ReDoc | http://127.0.0.1:8000/redoc |
| OpenAPI schema | http://127.0.0.1:8000/openapi.json |

Use Swagger to register and verify a platform user, authenticate,
complete the configured enterprise access workflow and exercise
the authorized APIs.

### 6. Enable incoming ServiceNow callbacks with ngrok

When ServiceNow runs in the cloud and FastAPI is on your local machine,
the PDI cannot call your machine's `localhost`. Use an authorized HTTPS
endpoint; ngrok is the local-development option.

Install ngrok separately using its [official Windows setup guide](https://ngrok.com/download/windows).
Authenticate the agent once with your own ngrok authtoken, then, in a **second
terminal** while FastAPI is running on port 8000:

```powershell
ngrok http 8000
```

Use the displayed HTTPS forwarding URL as the backend base URL in your
companion ServiceNow callback configuration, preserving the actual approval
and incident-resolution endpoint paths. Verify the exact paths in the local
Swagger/OpenAPI schema and ensure the sender matches the backend's
`WEBHOOK_API_KEY` authentication configuration. If the forwarding URL changes,
update the callback targets; keep both processes running for the live test.

> [!IMPORTANT]
> The tunnel is required for live callbacks only if no other authorized
> reachable endpoint exists. Local API calls, outbound ServiceNow requests,
> and mocked tests do not require ngrok solely for their own operation.
> A manual approval/provisioning or incident-resolution flow that depends on
> a callback can remain incomplete if delivery fails.
> Do not expose a debug server or an unrestricted public application.
> Restrict public access to necessary callback routes; keep credentials private
> and stop the tunnel when testing is finished.

See [Setup Guide — ngrok for local ServiceNow callbacks](docs/SETUP_GUIDE.md#ngrok-for-local-servicenow-callbacks)
for configuration, validation, and troubleshooting. ngrok is a separate
development utility, not a Python package in `requirements.txt`.

### 7. Run the complete workspace

After the one-time setup above, open three terminals in the repository root.
Ensure PostgreSQL is running and any configured local AI models are available.

| Terminal | Process | Command |
| --- | --- | --- |
| 1 | FastAPI backend (virtual environment active) | `python -m uvicorn app.main:app --host 127.0.0.1 --port 8000` |
| 2 | ngrok (only for live PDI callbacks) | `ngrok http 8000` |
| 3 | Local ITSM workspace | `node frontend/server.mjs` |

Open [the ITSM workspace](http://127.0.0.1:5177) in the browser.
For local testing without inbound PDI callbacks, leave Terminal 2 stopped.
For callback testing, complete Step 6, including the tunnel's ingress
restrictions and current HTTPS callback URLs. Keep the frontend local.

Verify the API connection using **Tools → System health**, then sign in or
register with an authorized development account. The frontend loads available
operations from OpenAPI; permissions and workflow prerequisites remain enforced
by the backend.

Stop each process with Ctrl+C when finished, closing the tunnel first.
For frontend-only troubleshooting and tests, see the
[workspace guide](frontend/README.md).

<a href="docs/SETUP_GUIDE.md"><img src="https://img.shields.io/badge/Complete%20Setup%20Guide-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik02IDNoMTJ2MThINnogTTkgN2g2IE05IDExaDYgTTkgMTVoNCIvPjwvc3ZnPg%3D%3D&amp;logoColor=white" height="28" alt="Complete Setup Guide"></a>

---

## Testing

The test suite exercises application behavior, validation, identity
and access services, AI providers, persistence, Problem analysis,
candidate governance, execution recovery and routing.

Run tests in an isolated environment with a dedicated test database
and mocked external integrations as appropriate.

Never point destructive tests at a production database or
production ServiceNow instance.

### Run the complete regression suite

```powershell
python -m pytest tests -q
```

### Run focused Problem routing tests

```powershell
python -m pytest tests/test_problem_routing_service.py -v
```

### Verify database and dependency consistency

```powershell
python -m alembic current

python -m alembic heads

python -m pip check
```

### Validation snapshot — December 25, 2026

<p align="center">
  <img src="https://img.shields.io/badge/1%2C619%20Regression%20Tests%20Passed-15803D?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxjaXJjbGUgY3g9IjEyIiBjeT0iMTIiIHI9IjkiLz48cGF0aCBkPSJtOCAxMiAzIDMgNS02Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="28" alt="Regression tests">
  &nbsp;
  <img src="https://img.shields.io/badge/147%20Subtests%20Passed-15803D?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxjaXJjbGUgY3g9IjEyIiBjeT0iMTIiIHI9IjkiLz48cGF0aCBkPSJtOCAxMiAzIDMgNS02Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="28" alt="Subtests">
  &nbsp;
  <img src="https://img.shields.io/badge/35%20Problem%20Routing%20Tests%20Passed-15803D?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxjaXJjbGUgY3g9IjEyIiBjeT0iMTIiIHI9IjkiLz48cGF0aCBkPSJtOCAxMiAzIDMgNS02Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="28" alt="Problem routing tests">
</p>

| Validation | Result |
| :--- | :--- |
| Full regression suite | 1,619 passed in 19.61 seconds |
| Pytest subtests | 147 passed |
| Focused security/JWT/OTP regression | 26 passed in 3.81 seconds (included in full suite) |
| Problem routing suite | 35 passed, included in the full suite (23 Dec) |
| Approval decision email suite | 12 passed in 0.37 seconds, included in full suite (24 Dec) |
| Alembic migration head | `b7e1c2d3f4a5` (head; verified fresh and existing database upgrades, no schema drift) |
| Dependency consistency | No broken requirements found after dependency upgrades |
| Requirements pins | 12 targeted dependency version updates, validated by the full regression suite |
| Dependency vulnerability audit | 0 known vulnerabilities reported by pip-audit for pinned requirements (1-2 Jan 2027); previously 97 reported entries |
| ServiceNow integration | PDI Problem lifecycle and approval/rejection email demonstrations completed |

One Starlette/httpx TestClient deprecation warning remained.

These results describe the tested local environment and exercised
PDI workflows. They do not establish production readiness or a
general AI-accuracy percentage. A clean installation on an independent
machine has not been established by this validation snapshot.


<a href="docs/TESTING.md"><img src="https://img.shields.io/badge/Explore%20Testing%20and%20Validation-15803D?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxjaXJjbGUgY3g9IjEyIiBjeT0iMTIiIHI9IjkiLz48cGF0aCBkPSJtOCAxMiAzIDMgNS02Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="28" alt="Explore Testing"></a>

### Validation snapshot — January 2, 2027

| Validation | Observed result |
| --- | --- |
| Backend regression after targeted dependency upgrades | 1,619 passed, 147 subtests passed; one existing deprecation warning |
| Dependency security audit | Zero known vulnerabilities reported by the pinned Python requirements audit at the time; not a guarantee of future security |
| Runtime / development separation | 78 runtime and 25 development-only pins; all 103 tested versions preserved |
| Frontend automated checks | 5 passed, including Docker bridge origin restrictions |
| GitHub Actions | All three PR #8 checks passed: backend and migrations, frontend tests, Docker Compose smoke test |
| Live Docker Compose | PostgreSQL, FastAPI, frontend and optional ngrok started together |
| Live access and incident workflows | Registration, OTP, sign-in, ServiceNow approval, identity mapping, incident creation and both callback-driven emails validated |
| Callback exposure | Public documentation request rejected (403); approval callback without webhook authentication rejected (401) |
| Live Docker Problem Management | 17 historical incidents analyzed, two recurring RCA patterns identified; submission and reviewer queue requests succeeded, but no eligible candidate was registered |

Full live Docker candidate approval and execution were not exercised.
Intermittent malformed Gemini causal-evidence responses caused some RCA
requests to fail before a later successful attempt; strict evidence validation
remains intact. Python dependency auditing is separate from container image
security: unresolved Docker image advisories require remediation before
production exposure.

See [Testing](docs/TESTING.md), [CI](docs/CI.md) and [Docker](docs/DOCKER.md)
for reproducible commands and validation scope.

---

## Security and reliability

The platform combines security controls and workflow-level safeguards
rather than treating AI output as a trusted execution instruction.

| Control | Purpose |
| :--- | :--- |
| OAuth2 Bearer + JWT | Validate signed tokens, persisted sessions and active, verified, non-deleted users; separate enterprise authorization checks |
| Refresh-token rotation | Replace refresh token on use; signed replay revokes the session family |
| Logout | Revoke the current session, not unrelated logins |
| Persistent abuse protection | PostgreSQL-backed rate-limit buckets, login-attempt limits and OTP attempt/resend controls |
| Identity lookup | Restrict automatic ServiceNow query input and require a unique eligible matching identity |
| Access request authorization | Require bearer authentication and a matching verified account email |
| Email rendering | Escape untrusted template values; preserve trusted local HTML layout |
| Password hashing | Protect stored account credentials |
| Email verification | Verify platform account email ownership |
| Enterprise access approval | Govern access to protected ServiceNow operations |
| ServiceNow identity mapping | Associate authorized platform users with ServiceNow identities |
| Webhook authentication | Protect configured callback integrations |
| Explicit Problem access policies | Restrict candidate submission and review operations |
| Independent candidate review | Enforce separation of duties |
| Snapshot verification | Bind approval to reviewed evidence |
| Correlation and persisted state | Support repeat execution and uncertain outcome recovery |
| Incident linking checkpoints | Recover from partial association failures |
| Remote verification | Confirm actual ServiceNow record outcomes |
| Conservative routing | Avoid arbitrary assignment and unintended ownership changes |
| Approval email after commit | Row-level decision lock and existing processed-callback guard; log email failure without undoing the decision |

Client compatibility: existing session-less JWTs must be replaced by a new login after upgrading. Refresh clients must store the newest token pair and serialize refresh requests. See [API Reference](docs/API_REFERENCE.md#refresh-and-logout).

These controls reduce specific workflow risks but do not replace
production security assessment, infrastructure hardening or operational
monitoring.

---

## Scope and limitations

The platform is an engineering implementation validated through automated
tests and ServiceNow Personal Developer Instance demonstrations.

Its current boundaries are documented explicitly:

- Incident-classification fallback is distinct from experimental causal analysis.
- Causal detection is optional and depends on the configured runtime provider.
- Multi-view similarity calibration is experimental and is not connected
  to the default analysis path.
- Model-generated RCA depends on available incident evidence and requires
  qualified human review.
- Automatic assignment does not implement workload-aware balancing among
  multiple group members.
- PostgreSQL and ServiceNow do not share a single atomic transaction.
  Recovery relies on persisted state, correlation identifiers,
  checkpoints and remote verification.
- The demonstrated PDI Problem closure was simulated rather than a
  verified infrastructure fix.
- Approval decision email delivery is best-effort. No durable notification outbox, automatic retry queue or guaranteed delivery is implemented.
- Scheduled autonomous analysis, production deployment and additional
  account-recovery workflows are outside the verified milestone.
- Targeted Python dependency audit remediation was completed and regression-tested in January 2027. Startup secret-strength enforcement, full account-enumeration prevention and container-image advisory remediation remain follow-up work. Historical credentials must be treated as exposed until confirmed retired or rotated. Do not treat application-level hardening or a passing dependency audit as a complete security assessment.
- The native ServiceNow companion application is maintained separately. The local API workspace lives in `frontend/`.

<a href="docs/DESIGN_DECISIONS.md"><img src="https://img.shields.io/badge/Explore%20Design%20Decisions-475569?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik0xMiA1Yy0yLTItNi0yLTktMXYxNWMzLTEgNy0xIDkgMSAyLTIgNi0yIDktMVY0Yy0zLTEtNy0xLTkgMXYxNSIvPjwvc3ZnPg%3D%3D&amp;logoColor=white" height="28" alt="Explore Design Decisions"></a>

---

## Continue reading

The complete engineering documentation is organized into seven
progressive chapters.

```text
docs/
├── SETUP_GUIDE.md
├── ARCHITECTURE.md
├── WORKFLOWS.md
├── API_REFERENCE.md
├── AI_EVALUATION.md
├── TESTING.md
├── DESIGN_DECISIONS.md
└── assets/
    └── screenshots/
```

<p align="center">
  <a href="docs/SETUP_GUIDE.md">
    <img src="https://img.shields.io/badge/Start%20Reading-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik00IDEyaDE1IE0xMyA2bDYgNi02IDYiLz48L3N2Zz4%3D&amp;logoColor=white" height="28" alt="Start Reading">
  </a>
  &nbsp;
  <a href="#documentation-navigator">
    <img src="https://img.shields.io/badge/Back%20to%20Documentation-475569?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Im0zIDEwIDktNyA5IDcgTTUgOXYxMmgxNFY5IE0xMCAyMXYtN2g0djciLz48L3N2Zz4%3D&amp;logoColor=white" height="28" alt="Documentation Contents">
  </a>
</p>

---
## Project components

The project provides the backend and local ITSM workspace in this repository, with a separate native ServiceNow application installation package.

| Component | Responsibility | Availability |
| :--- | :--- | :--- |
| ServiceNow AI Platform | FastAPI backend, local API workspace, AI orchestration, identity management, approvals, Incident Management and Problem Management | <a href="https://github.com/ANSH-TAANK/servicenow-ai-platform"><img src="https://img.shields.io/badge/GitHub-24292F?style=flat&amp;logo=github&amp;logoColor=white" height="26" alt="GitHub"></a> |
| ServiceNow Companion Application | Native ServiceNow application, enterprise approval workflows, operational dashboards and platform integrations | <a href="https://github.com/ANSH-TAANK/servicenow-ai-platform/releases/tag/servicenow-preview-2026-12-31"><img src="https://img.shields.io/badge/Installation%20Package-007F73?style=flat&amp;logo=github&amp;logoColor=white" height="26" alt="Installation package"></a> |

The native companion application is installed inside ServiceNow and communicates
with the FastAPI backend through REST integrations. Download its installation
preview from the release above and follow the included installation guide.
Fresh-instance validation is pending.

---

## License and author

This project is distributed under the [MIT License](LICENSE).

Developed by **Ansh Taank**.

<p align="center">
  <a href="https://github.com/ANSH-TAANK">
    <img src="https://img.shields.io/badge/GitHub-24292F?style=flat&logo=github&logoColor=white" height="30" alt="GitHub">
  </a>
  &nbsp;
  <a href="https://www.linkedin.com/in/ansh-taank/">
    <img src="https://img.shields.io/badge/LinkedIn-0A66C2?style=flat&logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCI%2BPHJlY3QgeD0iMiIgeT0iMiIgd2lkdGg9IjIwIiBoZWlnaHQ9IjIwIiByeD0iMyIgZmlsbD0iI2ZmZiIvPjxwYXRoIGZpbGw9IiMwQTY2QzIiIGQ9Ik02IDloM3Y5SDZ6bTEuNS00YTEuNSAxLjUgMCAxIDAgMCAzIDEuNSAxLjUgMCAwIDAgMC0zek0xMSA5aDN2MS4zYy41LS45IDEuNS0xLjUgMi44LTEuNSAyIDAgMy4yIDEuMyAzLjIgMy43VjE4aC0zdi01YzAtMS4xLS41LTEuNy0xLjQtMS43LTEgMC0xLjYuNy0xLjYgMS43djVoLTN6Ii8%2BPC9zdmc%2B" height="30" alt="LinkedIn">
  </a>
</p>

## Docker Compose (optional)

Run the frontend, FastAPI backend and PostgreSQL together in an isolated local environment. Optional ngrok integration enables live ServiceNow callbacks.

**Environment configuration**

| Setup | Required private files | Template / generator |
|---|---|---|
| Native local setup | `.env` | `.env.example` |
| Docker smoke testing | `.env.docker` | `python scripts/init_docker_env.py` |
| Docker with live callbacks | `.env.docker`, `.env.ngrok` | Docker generator and `ngrok.env.example` |

Private environment files are excluded from Git. Only templates are committed.


See the [Docker setup guide](docs/DOCKER.md) for configuration, startup, validation and cleanup instructions.

The Docker database is separate from the existing local PostgreSQL database.

### One-command Docker startup

For first-time setup, configure the private environment files using the
[Docker guide](docs/DOCKER.md). The default smoke-test profile requires no
live ServiceNow, Gemini, Resend or ngrok credentials.

Start the three-service smoke-test stack:

```powershell
python scripts/init_docker_env.py
docker compose --env-file .env.docker up -d --build --wait
```

For a configured live environment, provision the authorized ServiceNow and
email settings, copy the ngrok template to a private `.env.ngrok` if it does
not exist, and use the existing authorized HTTPS domain and matching webhook
key. Keep the original local backend and ngrok agent stopped during the
Docker callback test.

Start all four services with one command:

```powershell
docker compose --env-file .env.docker --env-file .env.ngrok --profile live up -d --build --wait
```

| Docker service | Access |
| --- | --- |
| Frontend | [http://127.0.0.1:5178/](http://127.0.0.1:5178/) |
| FastAPI / Swagger | [http://127.0.0.1:8001/docs](http://127.0.0.1:8001/docs) |
| PostgreSQL | Internal Compose service; independent persistent database |
| ngrok (optional live profile) | Existing authorized HTTPS domain; approval and incident-resolution POST callbacks only |

The normal local three-terminal setup remains available. Docker Problem
Management submitter and reviewer UUIDs must refer to distinct eligible
Docker database users, not copied UUIDs from the native local database.

Stop the live stack while preserving database data:

```powershell
docker compose --env-file .env.docker --env-file .env.ngrok --profile live down
```

Do not use `down -v` unless deliberately deleting the Docker database volume.
The live setup is for authorized local development, not production deployment.
See [Docker configuration and validation](docs/DOCKER.md) for details.

---

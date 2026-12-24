"""
Application Entry Point

Purpose:

- Create the FastAPI application.
- Configure the application.
- Register all application components.

This is the application's entry point.
"""

from fastapi import FastAPI
from fastapi.responses import RedirectResponse

from app.api.router import router as api_router
from app.core.config import settings
from app.core.lifespan import lifespan
from app.core.logging import configure_logging, get_logger
from app.exceptions.handlers import register_exception_handlers

logger = get_logger(__name__)


# Application Factory


def create_app() -> FastAPI:
    """
    Create and configure the FastAPI application.
    """

    configure_logging()

    logger.info("Creating FastAPI application.")

    app = FastAPI(
        title=settings.application.name,
        summary=(
            "AI-powered ServiceNow ITSM, Problem Management, "
            "Root Cause Analysis and secure enterprise workflows."
        ),
        description="""
## Enterprise ServiceNow AI Platform

An AI-powered IT Service Management backend integrating intelligent
incident processing, evidence-driven Problem Management, enterprise
identity and secure workflow automation with ServiceNow.

### Intelligent Incident Management

- AI-powered incident classification and standardization.
- Google Gemini, Ollama and Rule Engine fallback.
- Intelligent routing across 12 assignment groups.
- Priority-based SLA integration.
- Automated incident creation and resolution notifications.

### AI-Powered Problem Management and RCA

- Historical incident analysis and recurring pattern detection.
- Hybrid lexical and semantic similarity analysis.
- Configurable causal evidence extraction.
- Evidence-driven root cause analysis and remediation recommendations.
- Lifecycle-aware duplicate Problem detection.
- Human-in-the-loop candidate review and approval.
- Native ServiceNow Problem creation and incident association.
- Execution checkpoints, reconciliation and partial failure recovery.

### Enterprise Identity and Access Management

- User registration and email verification.
- OAuth2 password-form authentication and JWT tokens.
- ServiceNow identity verification and account mapping.
- Automatic and manual enterprise access approval.
- Secure callback-based user provisioning.
- Authorization controls and separation of duties.

### Authentication and Security

- Persistent PostgreSQL-backed authentication sessions.
- Refresh token rotation and replay detection.
- Session revocation and authenticated logout.
- Persistent rate limiting and OTP abuse protection.
- Encoded-query injection protection.
- Authenticated account ownership validation.
- Centralized HTML escaping for transactional emails.

### Transactional Email Notifications

- Account email verification.
- Enterprise access approved.
- Enterprise access rejected.
- Incident creation confirmation.
- Incident resolution notification.

### Getting Started

1. Register a platform account.
2. Verify your email address.
3. Use the **Authorize** button to authenticate.
4. Request enterprise access if required.
5. Explore protected Incident and Problem Management APIs.

Use the latest refresh token when renewing a session.
Logout revokes the current session.
Rate-limited requests return HTTP 429 with retry information.

ServiceNow callbacks require a reachable HTTPS endpoint.
For local development, an ngrok tunnel can be used.

### Technology Stack

**Python | FastAPI | PostgreSQL | SQLAlchemy | Alembic |
ServiceNow | Google Gemini | Ollama | JWT | Resend**

### API Information

- **API version:** v1
- **Default base path:** `/api/v1`
- **Regression validation:** 1,619 tests and 147 subtests passed
- **License:** MIT

### Project Documentation

- [GitHub Repository](https://github.com/ANSH-TAANK/servicenow-ai-platform)
- [Setup Guide](https://github.com/ANSH-TAANK/servicenow-ai-platform/blob/main/docs/SETUP_GUIDE.md)
- [API Reference](https://github.com/ANSH-TAANK/servicenow-ai-platform/blob/main/docs/API_REFERENCE.md)
- [Architecture](https://github.com/ANSH-TAANK/servicenow-ai-platform/blob/main/docs/ARCHITECTURE.md)
- [Latest Release](https://github.com/ANSH-TAANK/servicenow-ai-platform/releases/latest)

AI-generated RCA requires qualified human review.
""",
        version=settings.application.version,
        contact={
            "name": "Ansh Taank",
            "email": "anshtaank24@gmail.com",
            "url": "https://github.com/ANSH-TAANK",
        },
        license_info={
            "name": "MIT License",
            "identifier": "MIT",
        },
        lifespan=lifespan,
    )

    # Exception Handlers

    register_exception_handlers(app)

    # API Routes

    app.include_router(api_router)

    # Root Endpoint

    @app.get(
        "/",
        include_in_schema=False,
    )
    def root() -> RedirectResponse:
        """
        Redirect users to Swagger UI.
        """

        return RedirectResponse(
            url="/docs",
            status_code=307,
        )

    # Health Endpoint

    @app.get(
        "/health",
        tags=["Health"],
        summary="Application Health Check",
    )
    def health() -> dict:
        """
        Verify that the application is running.
        """

        return {
            "status": "healthy",
            "application": settings.application.name,
            "version": settings.application.version,
        }

    logger.info("FastAPI application created.")

    return app


# Application Instance

app = create_app()

import os
from typing import Any, Callable
from uuid import UUID

from dotenv import load_dotenv

from app.core.settings import (
    AISettings,
    APISettings,
    ApplicationSettings,
    DatabaseSettings,
    EmailSettings,
    HTTPSettings,
    LoggingSettings,
    SecuritySettings,
    ServiceNowSettings,
    Settings,
    WebhookSettings,
)

# ============================================================
# Load Environment Variables
# ============================================================

ENV_FILE = os.getenv(
    "ENV_FILE",
    ".env",
)

load_dotenv(
    dotenv_path=ENV_FILE,
    override=True,
)

# ============================================================
# Environment Helper
# ============================================================


def get_env(
    key: str,
    default: Any = None,
    cast: Callable = str,
) -> Any:
    """
    Read an environment variable and optionally
    convert it to the required type.
    """

    value = os.getenv(key, default)

    if value is None:
        raise ValueError(f"Environment variable '{key}' is missing.")

    if cast is bool:
        return str(value).lower() == "true"

    return cast(value)


# ============================================================
# UUID Allowlist Parser
# ============================================================


def parse_uuid_allowlist(value: str) -> frozenset[UUID]:
    """
    Parse a comma-separated list of platform user IDs.

    An empty value grants no permissions.

    Invalid UUIDs cause configuration loading to fail.
    """

    if not value.strip():
        return frozenset()

    return frozenset(UUID(item.strip()) for item in value.split(","))


# ============================================================
# Settings Loader
# ============================================================


def _load_settings() -> Settings:
    """
    Build the application's Settings object
    from environment variables.
    """

    application = ApplicationSettings(
        name=get_env("APP_NAME"),
        version=get_env("APP_VERSION"),
        environment=get_env("APP_ENV"),
        debug=get_env(
            "DEBUG",
            cast=bool,
        ),
    )

    ai = AISettings(
        default_provider=get_env("DEFAULT_AI_PROVIDER"),
        gemini_api_key=get_env("GEMINI_API_KEY"),
        gemini_model=get_env("GEMINI_MODEL"),
        ollama_base_url=get_env("OLLAMA_BASE_URL"),
        ollama_model=get_env("OLLAMA_MODEL"),
        # Root Cause Analysis Configuration
        gemini_rca_enabled=get_env(
            "GEMINI_RCA_ENABLED",
            default="false",
            cast=bool,
        ),
        # Semantic Embedding Configuration
        embedding_enabled=get_env(
            "EMBEDDING_ENABLED",
            default="true",
            cast=bool,
        ),
        ollama_embedding_model=get_env(
            "OLLAMA_EMBEDDING_MODEL",
            default="nomic-embed-text",
        ),
        gemini_embedding_enabled=get_env(
            "GEMINI_EMBEDDING_ENABLED",
            default="false",
            cast=bool,
        ),
        gemini_embedding_model=(
            get_env(
                "GEMINI_EMBEDDING_MODEL",
                default="",
            ).strip()
            or None
        ),
        embedding_timeout=get_env(
            "EMBEDDING_TIMEOUT",
            default="60",
            cast=int,
        ),
        problem_causal_detection_enabled=get_env(
            "PROBLEM_CAUSAL_DETECTION_ENABLED",
            default="false",
            cast=bool,
        ),
    )

    servicenow = ServiceNowSettings(
        url=get_env("SERVICENOW_URL"),
        username=get_env("SERVICENOW_USERNAME"),
        password=get_env("SERVICENOW_PASSWORD"),
        table=get_env("SERVICENOW_TABLE"),
    )

    api = APISettings(
        prefix=get_env("API_V1_PREFIX"),
    )

    logging = LoggingSettings(
        level=get_env("LOG_LEVEL"),
    )

    http = HTTPSettings(
        timeout=get_env(
            "HTTP_TIMEOUT",
            cast=int,
        ),
    )

    database = DatabaseSettings(
        host=get_env("DB_HOST"),
        port=get_env(
            "DB_PORT",
            cast=int,
        ),
        name=get_env("DB_NAME"),
        username=get_env("DB_USERNAME"),
        password=get_env("DB_PASSWORD"),
        echo=get_env(
            "DB_ECHO",
            cast=bool,
        ),
        pool_size=get_env(
            "DB_POOL_SIZE",
            cast=int,
        ),
        max_overflow=get_env(
            "DB_MAX_OVERFLOW",
            cast=int,
        ),
        pool_timeout=get_env(
            "DB_POOL_TIMEOUT",
            cast=int,
        ),
        pool_recycle=get_env(
            "DB_POOL_RECYCLE",
            cast=int,
        ),
    )

    security = SecuritySettings(
        access_token_secret=get_env("ACCESS_TOKEN_SECRET"),
        refresh_token_secret=get_env("REFRESH_TOKEN_SECRET"),
        jwt_algorithm=get_env("JWT_ALGORITHM"),
        access_token_expire_minutes=get_env(
            "ACCESS_TOKEN_EXPIRE_MINUTES",
            cast=int,
        ),
        refresh_token_expire_days=get_env(
            "REFRESH_TOKEN_EXPIRE_DAYS",
            cast=int,
        ),
        # Problem Management Authorization
        problem_authorized_instance_url=get_env(
            "PROBLEM_AUTHORIZED_INSTANCE_URL",
            default="",
        ),
        problem_submitter_user_ids=get_env(
            "PROBLEM_SUBMITTER_USER_IDS",
            default="",
            cast=parse_uuid_allowlist,
        ),
        problem_reviewer_user_ids=get_env(
            "PROBLEM_REVIEWER_USER_IDS",
            default="",
            cast=parse_uuid_allowlist,
        ),
    )

    email = EmailSettings(
        provider=get_env("EMAIL_PROVIDER"),
        resend_api_key=get_env("RESEND_API_KEY"),
        from_name=get_env("EMAIL_FROM_NAME"),
        from_email=get_env("EMAIL_FROM_ADDRESS"),
        test_mode=get_env(
            "EMAIL_TEST_MODE",
            default="false",
            cast=bool,
        ),
        test_recipient=get_env("EMAIL_TEST_RECIPIENT"),
    )

    webhook = WebhookSettings(
        api_key=get_env("WEBHOOK_API_KEY"),
    )

    return Settings(
        application=application,
        ai=ai,
        servicenow=servicenow,
        api=api,
        logging=logging,
        http=http,
        database=database,
        security=security,
        email=email,
        webhook=webhook,
    )


# ============================================================
# Singleton Settings Instance
# ============================================================

settings = _load_settings()

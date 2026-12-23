"""
Shared Gemini Client for Causal Analysis

Purpose:
- Centralize Gemini causal analysis configuration.
- Handle retryable API failures.
- Respect server-supplied retry delays.
- Bound retry attempts and total retry waiting time.

This module DOES NOT:
- Extract causal evidence.
- Perform clustering.
- Validate business response contracts.
- Modify ServiceNow records.
"""

import math
import re
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

from google import genai
from google.genai import errors, types

from app.core.logging import get_logger

logger = get_logger(__name__)


# ============================================================
# Retry Configuration
# ============================================================


MAX_ATTEMPTS = 3

MAX_TOTAL_RETRY_WAIT_SECONDS = 90.0

INITIAL_BACKOFF_SECONDS = 2.0

DEFAULT_RATE_LIMIT_WAIT_SECONDS = 60.0

RETRY_SAFETY_MARGIN_SECONDS = 1.0

RETRYABLE_STATUS_CODES = frozenset(
    {
        429,
        500,
        502,
        503,
        504,
    }
)


# ============================================================
# Gemini Client Construction
# ============================================================


def create_causal_gemini_client(
    *,
    api_key: str,
) -> genai.Client:
    """
    Create a Gemini client configured for application-managed
    retry handling.
    """

    return genai.Client(
        api_key=api_key,
        vertexai=False,
        http_options=types.HttpOptions.model_validate(
            {
                "retry_options": {
                    "attempts": 1,
                },
            }
        ),
    )


# ============================================================
# Structured Retry Delay
# ============================================================


def _extract_structured_retry_delay(
    exc: errors.APIError,
) -> float | None:
    """
    Read google.rpc.RetryInfo delays from API error details.
    """

    payload = exc.details

    if not isinstance(payload, dict):

        return None

    error = payload.get("error", payload)

    if not isinstance(error, dict):

        return None

    details = error.get("details", [])

    if not isinstance(details, list):

        return None

    delays: list[float] = []

    for item in details:

        if not isinstance(item, dict):

            continue

        if item.get("@type") != ("type.googleapis.com/google.rpc.RetryInfo"):

            continue

        value = item.get("retryDelay")

        if not isinstance(value, str):

            continue

        match = re.fullmatch(
            r"(\d+(?:\.\d+)?)s",
            value.strip(),
        )

        if match is None:

            continue

        delay = float(match.group(1))

        if math.isfinite(delay) and delay >= 0:

            delays.append(delay)

    return max(delays) if delays else None


# ============================================================
# HTTP Retry-After Header
# ============================================================


def _extract_header_retry_delay(
    exc: errors.APIError,
) -> float | None:
    """
    Support both numeric and HTTP-date Retry-After headers.
    """

    response = getattr(exc, "response", None)

    headers = getattr(response, "headers", None)

    if headers is None:

        return None

    value = headers.get("Retry-After")

    if not isinstance(value, str):

        return None

    value = value.strip()

    try:

        seconds = float(value)

        if math.isfinite(seconds) and seconds >= 0:

            return seconds

        return None

    except ValueError:

        pass

    try:

        retry_date = parsedate_to_datetime(value)

        if retry_date.tzinfo is None:

            retry_date = retry_date.replace(tzinfo=timezone.utc)

        now = datetime.now(timezone.utc)

        delay = (retry_date - now).total_seconds()

        return max(0.0, delay)

    except (
        TypeError,
        ValueError,
        OverflowError,
    ):

        return None


# ============================================================
# Retry Delay Selection
# ============================================================


def _calculate_retry_delay(
    *,
    exc: errors.APIError,
    attempt: int,
) -> float:
    """
    Calculate the retry delay without retrying earlier than
    the server-requested waiting period.
    """

    backoff = INITIAL_BACKOFF_SECONDS * (2 ** (attempt - 1))

    server_delays = [
        delay
        for delay in (
            _extract_structured_retry_delay(exc),
            _extract_header_retry_delay(exc),
        )
        if delay is not None
    ]

    if server_delays:

        return max(
            backoff,
            max(server_delays) + RETRY_SAFETY_MARGIN_SECONDS,
        )

    if exc.code == 429:

        return max(
            backoff,
            DEFAULT_RATE_LIMIT_WAIT_SECONDS,
        )

    return backoff


# ============================================================
# Public Gemini Generation Operation
# ============================================================


def generate_causal_content(
    *,
    client: genai.Client,
    model: str,
    prompt: str,
) -> types.GenerateContentResponse:
    """
    Execute a Gemini JSON-generation request with bounded
    application-managed retries.

    Nonretryable exceptions are propagated immediately.

    If a server asks for a waiting period exceeding the
    remaining retry budget, the exception is propagated
    instead of retrying prematurely.
    """

    config = types.GenerateContentConfig.model_validate(
        {
            "temperature": 0.0,
            "response_mime_type": "application/json",
        }
    )

    total_wait = 0.0

    for attempt in range(1, MAX_ATTEMPTS + 1):

        try:

            return client.models.generate_content(
                model=model,
                contents=prompt,
                config=config,
            )

        except errors.APIError as exc:

            if exc.code not in RETRYABLE_STATUS_CODES:

                raise

            if attempt >= MAX_ATTEMPTS:

                logger.warning(
                    "Gemini retry attempts exhausted. " "Status: %s, Attempts: %s.",
                    exc.code,
                    attempt,
                )

                raise

            delay = _calculate_retry_delay(
                exc=exc,
                attempt=attempt,
            )

            remaining_budget = MAX_TOTAL_RETRY_WAIT_SECONDS - total_wait

            if delay > remaining_budget:

                logger.warning(
                    "Gemini retry waiting budget exhausted. "
                    "Status: %s, Requested delay: %.2fs, "
                    "Remaining budget: %.2fs.",
                    exc.code,
                    delay,
                    remaining_budget,
                )

                raise

            logger.warning(
                "Retryable Gemini API failure. "
                "Status: %s, Attempt: %s/%s, "
                "Retrying in %.2f seconds.",
                exc.code,
                attempt,
                MAX_ATTEMPTS,
                delay,
            )

            time.sleep(delay)

            total_wait += delay

    raise RuntimeError("Unexpected Gemini retry execution state.")

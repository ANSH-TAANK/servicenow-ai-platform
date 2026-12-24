"""HTTP request limits for expensive or authentication-sensitive routes."""

from ipaddress import ip_address
from uuid import UUID

from fastapi import Depends, Request

from app.api.dependencies.auth import get_current_user_id
from app.application.auth.rate_limit import (
    INCIDENT_USER, LOGIN_IP, REFRESH_IP, REGISTRATION_IP, RESEND_IP, VERIFY_IP,
    RateLimitService,
)


def client_principal(request: Request) -> str:
    # Use the ASGI peer address. Configure trusted proxies at the ASGI server;
    # never trust arbitrary X-Forwarded-For supplied by callers here.
    host = request.client.host if request.client else "unknown"
    try:
        address = ip_address(host)
        if getattr(address, "ipv4_mapped", None):
            address = address.ipv4_mapped
        return str(address)
    except ValueError:
        return "unknown"


def get_rate_limit_service() -> RateLimitService:
    return RateLimitService()


async def limit_registration(
    request: Request, limiter: RateLimitService = Depends(get_rate_limit_service),
) -> None:
    await limiter.reserve(REGISTRATION_IP, client_principal(request))


async def limit_login(
    request: Request, limiter: RateLimitService = Depends(get_rate_limit_service),
) -> None:
    # Both JSON login and OAuth2 token endpoints use this same policy.
    await limiter.reserve(LOGIN_IP, client_principal(request))


async def limit_refresh(
    request: Request, limiter: RateLimitService = Depends(get_rate_limit_service),
) -> None:
    await limiter.reserve(REFRESH_IP, client_principal(request))


async def limit_verify_email(
    request: Request, limiter: RateLimitService = Depends(get_rate_limit_service),
) -> None:
    await limiter.reserve(VERIFY_IP, client_principal(request))


async def limit_resend_email(
    request: Request, limiter: RateLimitService = Depends(get_rate_limit_service),
) -> None:
    await limiter.reserve(RESEND_IP, client_principal(request))


async def limit_incident_user(
    user_id: UUID = Depends(get_current_user_id),
    limiter: RateLimitService = Depends(get_rate_limit_service),
) -> None:
    await limiter.reserve(INCIDENT_USER, str(user_id))

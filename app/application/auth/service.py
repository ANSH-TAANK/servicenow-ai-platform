"""
Authentication Service

Purpose:

- Handle authentication business logic.
- Coordinate validation, repositories, and security.
- Authenticate platform users.

This module DOES NOT:

- Define API routes.
- Access HTTP requests directly.
- Call ServiceNow APIs.
"""

from datetime import UTC, datetime, timedelta
from uuid import UUID

from pwdlib.exceptions import UnknownHashError
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.approval.integration import ApprovalIntegrationService
from app.application.approval.service import ApprovalService
from app.application.auth.exceptions import (
    AccessRequestAlreadyExistsError,
    AccessRequestIdentityMismatchError,
    EmailAlreadyExistsError,
    InvalidCredentialsError,
    UserAlreadyLinkedToServiceNowError,
    UserInactiveError,
    UsernameAlreadyExistsError,
    UserNotFoundError,
    UserNotVerifiedError,
    VerificationAlreadyCompletedError,
    VerificationAttemptsExceededError,
    VerificationCodeExpiredError,
    VerificationCodeInvalidError,
    VerificationCodeNotFoundError,
    VerificationResendLimitExceededError,
    VerificationResendTooSoonError,
)
from app.application.auth.rate_limit import LOGIN_ACCOUNT, RateLimitService
from app.application.auth.requests import (
    AccessRequestRequest,
    LoginRequest,
    RefreshTokenRequest,
    RegisterRequest,
    ResendVerificationRequest,
    UpdateUsernameRequest,
    VerifyEmailRequest,
)
from app.application.auth.responses import (
    LoginResponse,
    MessageResponse,
    UsernameAvailabilityResponse,
    UserResponse,
)
from app.application.auth.username_suggestions import UsernameSuggestionGenerator
from app.application.auth.validators import (
    normalize_email,
    normalize_username,
    validate_password,
    validate_username,
)
from app.core.constants import (
    BEARER_TOKEN_TYPE,
    MAX_OTP_RESEND_ATTEMPTS,
    MAX_OTP_VERIFICATION_ATTEMPTS,
    OTP_RESEND_COOLDOWN_SECONDS,
    OTP_RESEND_RESET_SECONDS,
    VERIFICATION_CODE_EXPIRATION_MINUTES,
)
from app.core.logging import get_logger
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
    generate_verification_code,
    hash_password,
    hash_verification_code,
    verify_password,
    verify_verification_code,
)
from app.domain.enums.approval import ApprovalStatus
from app.domain.verification.enums import VerificationPurpose, VerificationStatus
from app.infrastructure.database.models.user import User
from app.infrastructure.database.models.verification_code import VerificationCode
from app.infrastructure.database.repositories.user import UserRepository
from app.infrastructure.database.repositories.verification_code_repository import (
    VerificationCodeRepository,
)
from app.infrastructure.email.models import EmailMessage
from app.infrastructure.email.service import EmailService

logger = get_logger(__name__)


# ============================================================
# Authentication Service
# ============================================================


class AuthenticationService:
    """
    Handles authentication business logic.
    """

    # ========================================================
    # Constructor
    # ========================================================

    def __init__(
        self,
        db: AsyncSession,
        email_service: EmailService,
        rate_limiter: RateLimitService | None = None,
    ) -> None:
        """
        Initialize the authentication service.
        """

        self._db = db
        self._email_service = email_service
        self._rate_limiter = rate_limiter or RateLimitService()
        self._users = UserRepository(db)
        self._verification_codes = VerificationCodeRepository(db)
        self._username_generator = UsernameSuggestionGenerator()

    # ========================================================
    # Public Methods
    # ========================================================

    async def register(
        self,
        request: RegisterRequest,
    ) -> UserResponse:
        """
        Register a new platform user.
        """

        email = normalize_email(
            request.email,
        )

        username = normalize_username(
            request.username,
        )

        validate_username(
            username,
        )

        validate_password(
            request.password,
        )

        await self._ensure_user_does_not_exist(
            email=email,
            username=username,
        )

        user = User(
            username=username,
            full_name=request.full_name,
            email=email,
            password_hash=hash_password(
                request.password,
            ),
        )

        user = await self._users.create(
            user,
        )

        verification_code = generate_verification_code()

        logger.info(
            "Email verification code for %s.",
            user.email,
        )

        verification = VerificationCode(
            user_id=user.id,
            purpose=VerificationPurpose.EMAIL_VERIFICATION,
            status=VerificationStatus.PENDING,
            code_hash=hash_verification_code(
                verification_code,
            ),
            expires_at=self._calculate_verification_expiration(),
        )

        await self._verification_codes.create(
            verification,
        )

        await self._db.commit()

        email_message = EmailMessage(
            to_email=user.email,
            subject="Verify your ServiceNow AI Platform account",
            template="verification.html",
            context={
                "full_name": user.full_name,
                "otp": verification_code,
                "expiry_minutes": str(
                    VERIFICATION_CODE_EXPIRATION_MINUTES,
                ),
            },
        )

        await self._email_service.send_email(
            email_message,
        )

        return UserResponse.model_validate(
            user,
        )

    async def login(
        self,
        request: LoginRequest,
    ) -> LoginResponse:
        """
        Authenticate a platform user using
        an email address or username.
        """

        try:
            user = await self._get_user_by_identifier(
                request.identifier,
            )

        except UserNotFoundError as exc:
            raise InvalidCredentialsError(
                "Invalid identifier or password.",
            ) from exc

        # Reserve before password hashing; username and email aliases share
        # the same canonical account UUID. Failed attempts remain committed.
        reservation = await self._rate_limiter.reserve(LOGIN_ACCOUNT, str(user.id))

        if not user.password_hash:
            raise InvalidCredentialsError(
                "Invalid identifier or password.",
            )

        try:
            password_valid = verify_password(
                request.password,
                user.password_hash,
            )

        except UnknownHashError as exc:
            raise InvalidCredentialsError(
                "Invalid identifier or password.",
            ) from exc

        if not password_valid:
            raise InvalidCredentialsError(
                "Invalid identifier or password.",
            )

        await self._rate_limiter.refund_successful_login(reservation)

        if not user.is_verified:
            raise UserNotVerifiedError()

        user.last_login_at = datetime.now(
            UTC,
        )

        await self._users.update(
            user,
        )

        await self._db.commit()

        return self._generate_tokens(
            user,
        )

    async def refresh(
        self,
        request: RefreshTokenRequest,
    ) -> LoginResponse:
        """
        Refresh JWT tokens.
        """

        payload = decode_refresh_token(
            request.refresh_token,
        )

        try:
            user = await self._get_user_by_id(
                UUID(payload["sub"]),
            )

        except UserNotFoundError as exc:
            raise InvalidCredentialsError(
                "Invalid refresh token.",
            ) from exc

        return self._generate_tokens(
            user,
        )

    async def get_current_user(
        self,
        user_id: UUID,
    ) -> UserResponse:
        """
        Retrieve the currently authenticated user.
        """

        user = await self._get_user_by_id(
            user_id,
        )

        return UserResponse.model_validate(
            user,
        )

    async def update_username(
        self,
        user_id: UUID,
        request: UpdateUsernameRequest,
    ) -> UserResponse:
        """
        Update the authenticated user's username.
        """

        user = await self._get_user_by_id(
            user_id,
        )

        username = normalize_username(
            request.username,
        )

        validate_username(
            username,
        )

        if user.username == username:
            return UserResponse.model_validate(
                user,
            )

        if await self._username_exists(
            username,
        ):
            suggestions = await self._find_available_usernames(
                username,
            )

            raise UsernameAlreadyExistsError(
                suggestions=suggestions,
            )

        user.username = username

        await self._users.update(
            user,
        )

        await self._db.commit()

        return UserResponse.model_validate(
            user,
        )

    async def check_username_availability(
        self,
        username: str,
    ) -> UsernameAvailabilityResponse:
        """
        Check whether a username is available.

        If unavailable, return alternative
        username suggestions.
        """

        username = normalize_username(
            username,
        )

        validate_username(
            username,
        )

        if not await self._username_exists(
            username,
        ):
            return UsernameAvailabilityResponse(
                username=username,
                available=True,
                suggestions=[],
            )

        suggestions = await self._find_available_usernames(
            username,
        )

        return UsernameAvailabilityResponse(
            username=username,
            available=False,
            suggestions=suggestions,
        )

    async def _username_exists(
        self,
        username: str,
    ) -> bool:
        """
        Determine whether a username
        already exists.
        """

        user = await self._users.get_by_username(
            username,
        )

        return user is not None

    async def _find_available_usernames(
        self,
        username: str,
        *,
        limit: int = 3,
    ) -> list[str]:
        """
        Find available username suggestions.

        Args:
            username:
                Requested username.

            limit:
                Maximum number of suggestions.

        Returns:
            Available username suggestions.
        """

        available: list[str] = []

        generator_limit = max(
            limit * 5,
            20,
        )

        candidates = self._username_generator.generate(
            username,
            limit=generator_limit,
        )

        for candidate in candidates:

            if await self._username_exists(
                candidate,
            ):
                continue

            available.append(
                candidate,
            )

            if (
                len(
                    available,
                )
                >= limit
            ):
                break

        return available

    async def verify_email(
        self,
        request: VerifyEmailRequest,
    ) -> MessageResponse:

        user = await self._get_user_by_identifier(
            request.email,
        )

        verification = await self._get_latest_verification_code(
            user,
            VerificationPurpose.EMAIL_VERIFICATION,
        )

        self._ensure_verification_not_completed(
            verification,
        )

        self._ensure_verification_not_expired(
            verification,
        )

        if verification.failed_attempts >= MAX_OTP_VERIFICATION_ATTEMPTS:
            raise VerificationAttemptsExceededError()

        if not verify_verification_code(
            request.verification_code,
            verification.code_hash,
        ):
            verification.failed_attempts += 1
            exhausted = verification.failed_attempts >= MAX_OTP_VERIFICATION_ATTEMPTS
            if exhausted:
                verification.status = VerificationStatus.FAILED

            # Persist the failure BEFORE raising the HTTP error.
            await self._verification_codes.update(verification)
            await self._db.commit()
            if exhausted:
                raise VerificationAttemptsExceededError()
            raise VerificationCodeInvalidError()

        await self._mark_email_verified(
            user,
            verification,
        )

        integration = ApprovalIntegrationService(
            self._db,
        )

        servicenow_user = integration.find_servicenow_user(
            email=user.email,
        )

        if servicenow_user:
            existing_owner = await self._users.get_by_servicenow_sys_id(
                servicenow_user.sys_id,
            )
            if (
                (existing_owner is not None and existing_owner.id != user.id)
                or (
                    user.servicenow_sys_id is not None
                    and user.servicenow_sys_id != servicenow_user.sys_id
                )
            ):
                logger.warning("Automatic identity linking blocked for user %s.", user.id)
                servicenow_user = None

        if servicenow_user:
            logger.info(
                "User %s exists in ServiceNow.",
                user.email,
            )

            user.is_servicenow_user = True
            user.servicenow_sys_id = servicenow_user.sys_id
            user.servicenow_username = servicenow_user.username

            await self._users.update(
                user,
            )

            await integration.create_auto_approval(
                user_id=user.id,
            )

            await self._db.commit()

            return MessageResponse(
                message="Email verified successfully.",
            )

        logger.info(
            "No eligible ServiceNow identity for platform user %s.",
            user.id,
        )

        await self._db.commit()

        return MessageResponse(
            message="JUSTIFICATION_REQUIRED",
        )

    async def resend_verification(
        self,
        request: ResendVerificationRequest,
    ) -> MessageResponse:
        """Rotate an unverified account's OTP with persistent resend limits."""
        response = MessageResponse(
            message="If eligible, a new verification code will be sent.",
        )
        try:
            user = await self._get_user_by_identifier(request.email)
        except (UserNotFoundError, UserInactiveError):
            return response

        if user.is_verified:
            return response

        try:
            verification = await self._get_latest_verification_code(
                user, VerificationPurpose.EMAIL_VERIFICATION,
            )
        except VerificationCodeNotFoundError:
            return response

        # The locked verification row is authoritative if another request
        # completed verification while this transaction was waiting.
        if verification.status == VerificationStatus.VERIFIED:
            return response

        now = datetime.now(UTC)
        last_sent = verification.last_resend_at or verification.created_at
        elapsed = (now - last_sent).total_seconds()
        if elapsed < OTP_RESEND_COOLDOWN_SECONDS:
            raise VerificationResendTooSoonError()

        # Avoid permanently stranding a user after the bounded resend batch.
        # A new batch is available after one hour without a resend.
        if elapsed >= OTP_RESEND_RESET_SECONDS:
            verification.resend_attempts = 0
        if verification.resend_attempts >= MAX_OTP_RESEND_ATTEMPTS:
            raise VerificationResendLimitExceededError()

        code = generate_verification_code()
        verification.code_hash = hash_verification_code(code)
        verification.expires_at = now + timedelta(
            minutes=VERIFICATION_CODE_EXPIRATION_MINUTES,
        )
        verification.failed_attempts = 0
        verification.resend_attempts += 1
        verification.last_resend_at = now
        verification.status = VerificationStatus.PENDING
        verification.verified_at = None

        await self._verification_codes.update(verification)
        await self._db.commit()

        # Do not expose delivery outcomes or OTP values in the HTTP response.
        try:
            result = await self._email_service.send_email(
                EmailMessage(
                    to_email=user.email,
                    subject="Verify your ServiceNow AI Platform account",
                    template="verification.html",
                    context={
                        "full_name": user.full_name,
                        "otp": code,
                        "expiry_minutes": str(VERIFICATION_CODE_EXPIRATION_MINUTES),
                    },
                ),
            )
            if not result.success:
                logger.warning("Verification email resend not accepted for user %s.", user.id)
        except Exception:
            logger.warning("Verification email resend failed for user %s.", user.id)
        return response

    async def access_request(
        self,
        request: AccessRequestRequest,
        *,
        user_id: UUID,
    ) -> MessageResponse:
        """
        Submit a manual platform access request.
        """

        logger.info(
            "Processing access request for authenticated user %s.",
            user_id,
        )

        user = await self._get_user_by_id(user_id)

        # Keep the existing body contract, but never use it to select a user.
        if normalize_email(request.email) != normalize_email(user.email):
            raise AccessRequestIdentityMismatchError()

        if not user.is_verified:
            raise UserNotVerifiedError()

        if user.is_servicenow_user:
            logger.warning(
                "Access request rejected because user %s is already linked to ServiceNow.",
                user.id,
            )

            raise UserAlreadyLinkedToServiceNowError()

        approval_service = ApprovalService(
            self._db,
        )

        latest_approval = await approval_service.get_latest_approval(
            user.id,
        )

        if (
            latest_approval is not None
            and latest_approval.status == ApprovalStatus.PENDING
        ):
            logger.warning(
                "Duplicate access request blocked for user %s.",
                user.id,
            )

            raise AccessRequestAlreadyExistsError()

        integration = ApprovalIntegrationService(
            self._db,
        )

        await integration.create_manual_approval(
            user_id=user.id,
            full_name=user.full_name,
            username=user.username,
            email=user.email,
            access_justification=request.justification,
        )

        await self._db.commit()

        logger.info(
            "Manual access request submitted successfully for user %s.",
            user.id,
        )

        return MessageResponse(
            message="Access request submitted successfully.",
        )

    # ========================================================
    # Private Methods
    # ========================================================

    def _calculate_verification_expiration(
        self,
    ) -> datetime:
        """
        Calculate when a verification code expires.
        """

        return datetime.now(UTC) + timedelta(
            minutes=VERIFICATION_CODE_EXPIRATION_MINUTES,
        )

    async def _get_latest_verification_code(
        self,
        user: User,
        purpose: VerificationPurpose,
    ) -> VerificationCode:
        """
        Retrieve the latest verification code for a user.
        """

        verification = await self._verification_codes.get_latest_by_user_and_purpose(
            user_id=user.id,
            purpose=purpose,
            for_update=True,
        )

        if verification is None:
            raise VerificationCodeNotFoundError()

        return verification

    def _ensure_verification_not_completed(
        self,
        verification: VerificationCode,
    ) -> None:
        """
        Ensure the verification code has not already been used.
        """

        if verification.status == VerificationStatus.VERIFIED:
            raise VerificationAlreadyCompletedError()

    def _ensure_verification_not_expired(
        self,
        verification: VerificationCode,
    ) -> None:
        """
        Ensure the verification code has not expired.
        """

        if verification.expires_at < datetime.now(
            UTC,
        ):
            raise VerificationCodeExpiredError()

    async def _mark_email_verified(
        self,
        user: User,
        verification: VerificationCode,
    ) -> None:
        """
        Mark a user's email as verified.
        """

        user.is_verified = True

        verification.status = VerificationStatus.VERIFIED

        verification.verified_at = datetime.now(
            UTC,
        )

        await self._users.update(
            user,
        )

        await self._verification_codes.update(
            verification,
        )

    async def _ensure_user_does_not_exist(
        self,
        email: str,
        username: str,
    ) -> None:
        """
        Ensure a user with the given email or username
        does not already exist.
        """

        existing_user = await self._users.get_by_email(
            email,
        )

        if existing_user is not None:
            raise EmailAlreadyExistsError()

        if await self._username_exists(
            username,
        ):
            suggestions = await self._find_available_usernames(
                username,
            )

            raise UsernameAlreadyExistsError(
                suggestions=suggestions,
            )

    async def _get_user_by_id(
        self,
        user_id: UUID,
    ) -> User:
        """
        Retrieve a user by ID or raise an exception.
        """

        user = await self._users.get_by_id(
            user_id,
        )

        if user is None:
            raise UserNotFoundError(
                "User does not exist.",
            )

        self._ensure_user_is_active(
            user,
        )

        return user

    async def _get_user_by_identifier(
        self,
        identifier: str,
    ) -> User:
        """
        Retrieve a user using an email address
        or username.
        """

        if "@" in identifier:
            email = normalize_email(
                identifier,
            )

            user = await self._users.get_by_email(
                email,
            )

        else:
            username = normalize_username(
                identifier,
            )

            user = await self._users.get_by_username(
                username,
            )

        if user is None:
            raise UserNotFoundError(
                "User does not exist.",
            )

        self._ensure_user_is_active(
            user,
        )

        return user

    def _ensure_user_is_active(
        self,
        user: User,
    ) -> None:
        """
        Ensure the user account is active.
        """

        if not user.is_active or user.deleted_at is not None:
            raise UserInactiveError(
                "User account is inactive.",
            )

    def _generate_tokens(
        self,
        user: User,
    ) -> LoginResponse:
        """
        Generate authentication tokens.
        """

        access_token = create_access_token(
            subject=str(user.id),
        )

        refresh_token = create_refresh_token(
            subject=str(user.id),
        )

        return LoginResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type=BEARER_TOKEN_TYPE,
        )

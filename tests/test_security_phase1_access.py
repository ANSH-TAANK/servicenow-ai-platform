"""Security and valid-user behavior for access requests and identity operations."""

import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from app.api.dependencies.auth import get_auth_service, get_current_user_id
from app.api.dependencies import incident as incident_dependencies
from app.api.v1.endpoints.auth import router
from app.application.auth import service as auth_module
from app.application.auth.exceptions import (
    AccessRequestAlreadyExistsError, AccessRequestIdentityMismatchError,
    UserInactiveError, UserNotVerifiedError,
)
from app.application.auth.requests import AccessRequestRequest, VerifyEmailRequest
from app.application.auth.responses import MessageResponse
from app.application.identity.service import IdentityService
from app.domain.enums.approval import ApprovalStatus
from app.domain.enums.identity import IdentityStatus

EMAIL = "person@example.com"
SYS_ID = "a" * 32
JUSTIFICATION = "I need access to manage enterprise incidents."


def platform_user(**overrides):
    return SimpleNamespace(**{
        "id": uuid4(), "email": EMAIL, "username": "person",
        "full_name": "Example Person", "is_active": True,
        "deleted_at": None, "is_verified": True, "is_servicenow_user": False,
        "servicenow_sys_id": None, "servicenow_username": None, **overrides,
    })


class TestAccessRequestRoute(unittest.TestCase):
    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(router)
        self.service = SimpleNamespace(access_request=AsyncMock(
            return_value=MessageResponse(message="Access request submitted successfully."),
        ))
        self.app.dependency_overrides[get_auth_service] = lambda: self.service
        self.client = TestClient(self.app)
        self.payload = {"email": EMAIL, "justification": JUSTIFICATION}

    def test_no_bearer_token_cannot_submit(self):
        response = self.client.post("/auth/access-request", json=self.payload)
        self.assertEqual(response.status_code, 401)
        self.service.access_request.assert_not_awaited()

    def test_authenticated_subject_forwarded_to_service(self):
        user_id = uuid4()
        self.app.dependency_overrides[get_current_user_id] = lambda: user_id
        response = self.client.post("/auth/access-request", json=self.payload)
        self.assertEqual(response.status_code, 200)
        kwargs = self.service.access_request.await_args.kwargs
        self.assertEqual(kwargs["user_id"], user_id)
        self.assertEqual(kwargs["request"].email, EMAIL)


class TestAccessRequests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.user = platform_user()
        self.service = auth_module.AuthenticationService.__new__(
            auth_module.AuthenticationService
        )
        self.service._db = AsyncMock()
        self.service._users = SimpleNamespace(
            get_by_id=AsyncMock(return_value=self.user),
            get_by_email=AsyncMock(),
            get_by_servicenow_sys_id=AsyncMock(return_value=None),
            update=AsyncMock(),
        )
        self.approvals = SimpleNamespace(get_latest_approval=AsyncMock(return_value=None))
        self.integration = SimpleNamespace(
            create_manual_approval=AsyncMock(), create_auto_approval=AsyncMock(),
            find_servicenow_user=Mock(return_value=SimpleNamespace(
                sys_id=SYS_ID, username="person.snow", email=EMAIL, active=True,
            )),
        )
        self.enterContext(patch.object(auth_module, "ApprovalService", return_value=self.approvals))
        self.enterContext(patch.object(auth_module, "ApprovalIntegrationService",
            return_value=self.integration))

    async def submit(self, email=EMAIL):
        return await self.service.access_request(
            AccessRequestRequest(email=email, justification=JUSTIFICATION),
            user_id=self.user.id,
        )

    async def test_verified_unlinked_user_can_submit_own_request(self):
        response = await self.submit()
        self.assertEqual(response.message, "Access request submitted successfully.")
        self.service._users.get_by_id.assert_awaited_once_with(self.user.id)
        self.service._users.get_by_email.assert_not_awaited()
        self.integration.create_manual_approval.assert_awaited_once_with(
            user_id=self.user.id, full_name=self.user.full_name, username=self.user.username,
            email=EMAIL, access_justification=JUSTIFICATION,
        )
        self.service._db.commit.assert_awaited_once()

    async def test_cannot_submit_for_another_email(self):
        with self.assertRaises(AccessRequestIdentityMismatchError) as ctx:
            await self.submit("other@example.com")
        self.assertEqual(ctx.exception.status_code, 403)
        self.integration.create_manual_approval.assert_not_awaited()
        self.service._db.commit.assert_not_awaited()

    async def test_inactive_and_deleted_accounts_are_blocked(self):
        self.user.is_active = False
        with self.assertRaises(UserInactiveError):
            await self.submit()
        self.user.is_active = True
        self.user.deleted_at = object()
        with self.assertRaises(UserInactiveError):
            await self.submit()
        self.integration.create_manual_approval.assert_not_awaited()

    async def test_unverified_and_pending_accounts_cannot_duplicate_request(self):
        self.user.is_verified = False
        with self.assertRaises(UserNotVerifiedError):
            await self.submit()
        self.user.is_verified = True
        self.approvals.get_latest_approval.return_value = SimpleNamespace(
            status=ApprovalStatus.PENDING,
        )
        with self.assertRaises(AccessRequestAlreadyExistsError):
            await self.submit()
        self.integration.create_manual_approval.assert_not_awaited()

    async def verify(self):
        self.service._get_user_by_identifier = AsyncMock(return_value=self.user)
        self.service._get_latest_verification_code = AsyncMock(
            return_value=SimpleNamespace(code_hash="hash", failed_attempts=0),
        )
        self.service._ensure_verification_not_completed = Mock()
        self.service._ensure_verification_not_expired = Mock()
        self.service._mark_email_verified = AsyncMock()
        with patch.object(auth_module, "verify_verification_code", return_value=True):
            return await self.service.verify_email(
                VerifyEmailRequest(email=EMAIL, verification_code="123456"),
            )

    async def test_existing_unique_identity_still_auto_approves(self):
        result = await self.verify()
        self.assertEqual(result.message, "Email verified successfully.")
        self.assertTrue(self.user.is_servicenow_user)
        self.assertEqual(self.user.servicenow_sys_id, SYS_ID)
        self.integration.create_auto_approval.assert_awaited_once_with(user_id=self.user.id)

    async def test_missing_identity_keeps_manual_approval_workflow(self):
        self.integration.find_servicenow_user.return_value = None
        result = await self.verify()
        self.assertEqual(result.message, "JUSTIFICATION_REQUIRED")
        self.integration.create_auto_approval.assert_not_awaited()
        self.assertFalse(self.user.is_servicenow_user)
        self.service._db.commit.assert_awaited_once()

    async def test_existing_mapping_cannot_be_claimed_by_another_account(self):
        self.service._users.get_by_servicenow_sys_id.return_value = platform_user()
        result = await self.verify()
        self.assertEqual(result.message, "JUSTIFICATION_REQUIRED")
        self.assertIsNone(self.user.servicenow_sys_id)
        self.integration.create_auto_approval.assert_not_awaited()


class TestIdentityAndIncidentAccess(unittest.IsolatedAsyncioTestCase):
    async def test_identity_link_conflict_and_valid_match(self):
        user = platform_user()
        db = AsyncMock()
        users = SimpleNamespace(
            get_by_id=AsyncMock(return_value=user),
            get_by_servicenow_sys_id=AsyncMock(return_value=platform_user()),
            update=AsyncMock(),
        )
        service = IdentityService(db, users, SimpleNamespace(find_by_email=Mock(
            return_value=SimpleNamespace(sys_id=SYS_ID, username="person.snow", email=EMAIL),
        )))
        response = await service.verify_identity(user.id)
        self.assertEqual(response.status, IdentityStatus.NOT_LINKED)
        users.update.assert_not_awaited()
        users.get_by_servicenow_sys_id.return_value = None
        response = await service.verify_identity(user.id)
        self.assertEqual(response.status, IdentityStatus.LINKED)
        self.assertEqual(user.servicenow_sys_id, SYS_ID)
        db.commit.assert_awaited_once()

    async def test_incident_access_checks_account_state_before_approval(self):
        user = platform_user(is_servicenow_user=True, servicenow_sys_id=SYS_ID)
        users = SimpleNamespace(get_by_id=AsyncMock(return_value=user))
        approval = SimpleNamespace(can_user_login=AsyncMock(return_value=True))
        with patch.object(incident_dependencies, "UserRepository", return_value=users), \
             patch.object(incident_dependencies, "ApprovalService", return_value=approval):
            user.is_active = False
            with self.assertRaises(HTTPException):
                await incident_dependencies.require_incident_access(user.id, AsyncMock())
            user.is_active = True
            user.deleted_at = object()
            with self.assertRaises(HTTPException):
                await incident_dependencies.require_incident_access(user.id, AsyncMock())
            approval.can_user_login.assert_not_awaited()
            user.deleted_at = None
            result = await incident_dependencies.require_incident_access(user.id, AsyncMock())
            self.assertIs(result, user)
            approval.can_user_login.assert_awaited_once_with(user.id)

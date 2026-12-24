"""Regression tests for the ServiceNow lookup and email rendering boundaries."""

import unittest
from unittest.mock import Mock

from app.infrastructure.email.renderer import EmailTemplateRenderer
from app.infrastructure.servicenow.approval_service import ServiceNowApprovalService
from app.infrastructure.servicenow.user_service import ServiceNowUserService


EMAIL = "person+it@example.com"
SYS_ID = "a" * 32
RECORD = {
    "sys_id": SYS_ID,
    "user_name": "person.it",
    "email": EMAIL,
    "first_name": "Person",
    "last_name": "Example",
    "active": "true",
}


class TestIdentityLookup(unittest.TestCase):
    def setUp(self):
        self.client = Mock()
        self.client.get.return_value.json.return_value = {"result": [RECORD.copy()]}
        self.lookup = ServiceNowUserService(self.client).find_by_email
        self.approval_lookup = ServiceNowApprovalService(self.client).find_user_by_email

    def test_ordinary_email_and_existing_approval_adapter(self):
        for lookup in (self.lookup, self.approval_lookup):
            with self.subTest(lookup=lookup):
                user = lookup(EMAIL)
                self.assertEqual(user.sys_id, SYS_ID)
                self.assertEqual(user.email, EMAIL)
                self.assertTrue(user.active)
                params = self.client.get.call_args.kwargs["params"]
                self.assertEqual(params["sysparm_query"], "email=" + EMAIL)
                self.assertEqual(params["sysparm_limit"], "2")

    def test_unsafe_addresses_never_reach_servicenow(self):
        for email in ("name^part@example.com", "name%part@example.com",
                      "name@example.com\n", "name=part@example.com"):
            for lookup in (self.lookup, self.approval_lookup):
                with self.subTest(email=email, lookup=lookup):
                    self.assertIsNone(lookup(email))
        self.client.get.assert_not_called()

    def test_wrong_ambiguous_inactive_or_malformed_results(self):
        cases = [
            [],
            [RECORD.copy(), RECORD.copy()],
            [{**RECORD, "email": "different@example.com"}],
            [{**RECORD, "active": "false"}],
            [{**RECORD, "active": False}],
            [{k: v for k, v in RECORD.items() if k != "active"}],
            [{**RECORD, "active": 1}],
            [{**RECORD, "sys_id": "invalid"}],
            [{**RECORD, "user_name": ""}],
            [None],
            {"email": EMAIL},
            None,
        ]
        for result in cases:
            with self.subTest(result=result):
                self.client.get.return_value.json.return_value = {"result": result}
                self.assertIsNone(self.lookup(EMAIL))
                self.assertIsNone(self.approval_lookup(EMAIL))

    def test_case_insensitive_email_and_explicit_boolean_active(self):
        self.client.get.return_value.json.return_value = {
            "result": [{**RECORD, "email": EMAIL.upper(), "active": True}]
        }
        self.assertEqual(self.lookup(EMAIL).sys_id, SYS_ID)

    def test_transport_failure_is_not_treated_as_nonexistent_user(self):
        self.client.get.side_effect = RuntimeError("network unavailable")
        with self.assertRaises(RuntimeError):
            self.lookup(EMAIL)


class TestEmailRendering(unittest.TestCase):
    def test_all_templates_escape_values_without_destroying_markup(self):
        renderer = EmailTemplateRenderer()
        value = '<a href="https://example.invalid">A&B</a> {{ year }}'
        escaped = '&lt;a href=&quot;https://example.invalid&quot;&gt;A&amp;B&lt;/a&gt; &#123;&#123; year &#125;&#125;'
        templates = [
            ("verification.html", {"otp": "123456", "expiry_minutes": "10"}),
            ("identity_linked.html", {}),
            ("welcome.html", {}),
            ("password_reset.html", {"otp": "123456", "expiry_minutes": "10"}),
            ("access_approved.html", {"approval_number": "APR123"}),
            ("access_rejected.html", {"approval_number": "APR123", "rejection_reason": value}),
            ("incident_created.html", {"description": value, "short_description": value,
                "incident_number": "INC123", "category": "network", "subcategory": "dns",
                "assignment_group": "Network Support", "impact": "2", "urgency": "2"}),
            ("incident_resolution.html", {"incident_number": "INC123", "short_description": value,
                "priority": "3", "assignment_group": "Network Support", "resolved_by": "Operator",
                "resolution_code": "Solution provided", "resolved_at": "2026-12-24",
                "resolution_notes": value}),
        ]
        for template, context in templates:
            with self.subTest(template=template):
                result = renderer.render(template=template, title=value,
                    context={"full_name": value, **context})
                self.assertIn("<strong>" + escaped + "</strong>", result)
                self.assertIn("<title>" + escaped + "</title>", result)
                self.assertNotIn(value, result)
                self.assertNotIn("&amp;lt;a", result)
                self.assertNotIn("{{ content }}", result)
                self.assertIn("<table", result.lower())
                self.assertNotIn("{{ full_name }}", result)

    def test_plain_text_and_numeric_values_are_preserved(self):
        result = EmailTemplateRenderer().render(
            template="verification.html", title="Verify account",
            context={"full_name": "Example User", "otp": "123456", "expiry_minutes": "10"},
        )
        self.assertIn("Example User", result)
        self.assertIn("123456", result)
        self.assertIn("10", result)

"""
Rule Engine Provider

Purpose:
- Deterministic incident classification and assignment.
- Final fallback when Gemini and Ollama are unavailable.
- Route common enterprise issues to 12 approved ServiceNow groups.
- Preserve existing AI provider and incident response contracts.
"""

import re
from dataclasses import dataclass

from app.infrastructure.ai.base import AIProvider
from app.infrastructure.ai.enums import AIProviderType, ImpactLevel, UrgencyLevel
from app.infrastructure.ai.models import (
    AIProviderRequest,
    AIProviderResponse,
    IncidentPrediction,
)


@dataclass(frozen=True)
class RoutingRule:
    group: str
    title: str
    category: str
    subcategory: str
    phrases: tuple[str, ...]
    priority: int = 50
    impact: ImpactLevel = ImpactLevel.LOW
    urgency: UrgencyLevel = UrgencyLevel.LOW


class RuleEngineProvider(AIProvider):
    """
    Deterministic fallback provider.

    Routing order:
    1. Match specific issue phrases.
    2. Prefer more specific and higher-priority rules.
    3. Resolve the best matching assignment group.
    4. Use IT Service Desk if no rule matches.

    This provider does not call external AI services.
    """

    # ========================================================
    # Approved ServiceNow Groups
    # ========================================================

    GROUPS = (
        "IT Service Desk",
        "Network Support",
        "Application Support",
        "End User Computing",
        "Database Support",
        "IT Operations Management",
        "Facilities Management",
        "Facilities Maintenance",
        "HR & Payroll",
        "Workplace Services",
        "Physical Security",
        "Finance Operations",
    )

    # ========================================================
    # Routing Rules
    # ========================================================

    RULES = (
        # ---------------- HR & PAYROLL ----------------
        RoutingRule(
            group="HR & Payroll",
            title="Employee Leave Request",
            category="inquiry",
            subcategory="",
            phrases=(
                "sick leave",
                "medical leave",
                "annual leave",
                "casual leave",
                "earned leave",
                "maternity leave",
                "paternity leave",
                "leave application",
                "leave request",
                "apply for leave",
                "need leave",
                "want leave",
                "take leave",
                "leave approval",
                "leave balance",
                "time off",
                "day off",
                "vacation request",
                "attendance correction",
                "attendance issue",
                "attendance regularization",
                "absent from work",
            ),
            priority=95,
        ),
        RoutingRule(
            group="HR & Payroll",
            title="Payroll or Employee Benefits Issue",
            category="inquiry",
            subcategory="",
            phrases=(
                "payslip",
                "pay slip",
                "salary slip",
                "salary not credited",
                "salary delayed",
                "salary deduction",
                "salary discrepancy",
                "payroll issue",
                "payroll processing",
                "employee benefits",
                "provident fund",
                "gratuity",
                "tax declaration",
                "form 16",
                "employment verification",
                "experience letter",
                "relieving letter",
                "hr policy",
                "human resources",
                "employee onboarding",
                "employee offboarding",
            ),
            priority=85,
        ),
        # ---------------- NETWORK SUPPORT ----------------
        RoutingRule(
            group="Network Support",
            title="VPN Connectivity Issue",
            category="network",
            subcategory="vpn",
            phrases=(
                "vpn",
                "virtual private network",
                "remote network connection",
            ),
            priority=95,
            impact=ImpactLevel.MEDIUM,
            urgency=UrgencyLevel.MEDIUM,
        ),
        RoutingRule(
            group="Network Support",
            title="Wireless Network Issue",
            category="network",
            subcategory="wireless",
            phrases=(
                "wifi",
                "wi-fi",
                "wireless network",
                "wireless connection",
                "wireless access point",
            ),
            priority=90,
            impact=ImpactLevel.MEDIUM,
            urgency=UrgencyLevel.MEDIUM,
        ),
        RoutingRule(
            group="Network Support",
            title="Network Connectivity Issue",
            category="network",
            subcategory="",
            phrases=(
                "network outage",
                "network down",
                "internet down",
                "internet not working",
                "internet connection",
                "network connectivity",
                "lan issue",
                "wan issue",
                "ethernet issue",
                "packet loss",
                "high latency",
                "network latency",
                "router issue",
                "switch issue",
                "firewall connectivity",
                "cannot connect to network",
            ),
            priority=80,
            impact=ImpactLevel.MEDIUM,
            urgency=UrgencyLevel.MEDIUM,
        ),
        RoutingRule(
            group="Network Support",
            title="Network Configuration Issue",
            category="network",
            subcategory="",
            phrases=(
                "dns",
                "dhcp",
                "ip address",
                "ip conflict",
                "subnet",
                "gateway issue",
                "dns resolution",
                "dns lookup",
            ),
            priority=85,
            impact=ImpactLevel.MEDIUM,
            urgency=UrgencyLevel.MEDIUM,
        ),
        # ---------------- APPLICATION SUPPORT ----------------
        RoutingRule(
            group="Application Support",
            title="Application Failure or Error",
            category="software",
            subcategory="",
            phrases=(
                "application crash",
                "app crash",
                "application crashing",
                "app crashing",
                "software crash",
                "software crashing",
                "application error",
                "software error",
                "application bug",
                "software bug",
                "application not working",
                "app not working",
                "application not opening",
                "app not opening",
                "application failure",
                "software failure",
                "internal application error",
                "erp error",
                "crm error",
                "sap error",
                "servicenow error",
                "portal error",
                "portal not working",
                "application login error",
            ),
            priority=85,
            impact=ImpactLevel.MEDIUM,
            urgency=UrgencyLevel.MEDIUM,
        ),
        RoutingRule(
            group="Application Support",
            title="Email Application Issue",
            category="software",
            subcategory="email",
            phrases=(
                "outlook crash",
                "outlook crashing",
                "outlook not opening",
                "outlook error",
                "email application error",
                "email not syncing",
                "mailbox error",
                "email client issue",
            ),
            priority=90,
        ),
        # ---------------- END USER COMPUTING ----------------
        RoutingRule(
            group="End User Computing",
            title="Printer or Peripheral Issue",
            category="hardware",
            subcategory="",
            phrases=(
                "printer",
                "scanner",
                "keyboard",
                "mouse",
                "monitor",
                "webcam",
                "headset",
                "docking station",
                "peripheral device",
            ),
            priority=80,
        ),
        RoutingRule(
            group="End User Computing",
            title="Laptop or Desktop Hardware Issue",
            category="hardware",
            subcategory="",
            phrases=(
                "laptop",
                "desktop computer",
                "computer hardware",
                "screen broken",
                "screen flickering",
                "battery failure",
                "battery replacement",
                "laptop overheating",
                "computer overheating",
                "ram failure",
                "hard disk failure",
                "ssd failure",
                "hardware replacement",
            ),
            priority=75,
        ),
        # ---------------- DATABASE SUPPORT ----------------
        RoutingRule(
            group="Database Support",
            title="Database Service Issue",
            category="database",
            subcategory="",
            phrases=(
                "database",
                "mysql",
                "postgresql",
                "postgres",
                "oracle database",
                "sql server",
                "mssql",
                "db2",
                "database connection",
                "database timeout",
                "database deadlock",
                "database replication",
                "database corruption",
                "database query",
                "sql query",
                "slow query",
                "query performance",
                "database backup",
            ),
            priority=85,
            impact=ImpactLevel.MEDIUM,
            urgency=UrgencyLevel.MEDIUM,
        ),
        # ---------------- IT OPERATIONS ----------------
        RoutingRule(
            group="IT Operations Management",
            title="Server or Infrastructure Issue",
            category="inquiry",
            subcategory="",
            phrases=(
                "server down",
                "server outage",
                "server unavailable",
                "server failure",
                "infrastructure outage",
                "infrastructure monitoring",
                "cpu utilization",
                "memory utilization",
                "disk utilization",
                "storage failure",
                "backup failure",
                "backup job failed",
                "scheduled job failed",
                "cron job failed",
                "virtual machine down",
                "vm down",
                "production environment down",
                "deployment infrastructure",
            ),
            priority=85,
            impact=ImpactLevel.MEDIUM,
            urgency=UrgencyLevel.MEDIUM,
        ),
        # ---------------- FACILITIES MANAGEMENT ----------------
        RoutingRule(
            group="Facilities Management",
            title="Office Cleaning or Hygiene Request",
            category="inquiry",
            subcategory="",
            phrases=(
                "office cleaning",
                "cleaning request",
                "housekeeping",
                "janitorial",
                "sanitation",
                "hygiene issue",
                "restroom cleaning",
                "washroom cleaning",
                "garbage collection",
                "waste collection",
                "trash removal",
                "pest control",
                "office cleanliness",
                "dirty washroom",
                "dirty restroom",
                "clean the office",
            ),
            priority=85,
        ),
        # ---------------- FACILITIES MAINTENANCE ----------------
        RoutingRule(
            group="Facilities Maintenance",
            title="Building Maintenance or Repair",
            category="inquiry",
            subcategory="",
            phrases=(
                "air conditioner",
                "air conditioning",
                "ac not working",
                "ac repair",
                "hvac",
                "plumbing",
                "water leakage",
                "water leak",
                "leaking pipe",
                "pipe burst",
                "electrical fault",
                "electrical repair",
                "power socket",
                "broken switch",
                "broken light",
                "light not working",
                "ceiling repair",
                "building repair",
                "building maintenance",
                "broken door",
                "broken window",
                "elevator issue",
                "lift not working",
                "furniture repair",
            ),
            priority=85,
        ),
        # ---------------- WORKPLACE SERVICES ----------------
        RoutingRule(
            group="Workplace Services",
            title="Workplace Services Request",
            category="inquiry",
            subcategory="",
            phrases=(
                "desk allocation",
                "desk booking",
                "desk reservation",
                "seat allocation",
                "seating arrangement",
                "office seating",
                "meeting room",
                "conference room",
                "room booking",
                "room reservation",
                "office supplies",
                "stationery request",
                "workspace allocation",
                "workspace request",
                "workstation allocation",
                "office relocation",
                "desk relocation",
            ),
            priority=80,
        ),
        # ---------------- PHYSICAL SECURITY ----------------
        RoutingRule(
            group="Physical Security",
            title="Physical Security or Building Access Issue",
            category="inquiry",
            subcategory="",
            phrases=(
                "access card",
                "id card replacement",
                "building access",
                "office entry",
                "visitor pass",
                "visitor badge",
                "security guard",
                "security incident",
                "unauthorized entry",
                "unauthorized visitor",
                "lost access badge",
                "lost id card",
                "physical security",
                "door access",
                "entry gate",
                "security checkpoint",
            ),
            priority=90,
        ),
        # ---------------- FINANCE OPERATIONS ----------------
        RoutingRule(
            group="Finance Operations",
            title="Finance or Reimbursement Request",
            category="inquiry",
            subcategory="",
            phrases=(
                "expense reimbursement",
                "reimbursement",
                "travel expense",
                "travel claim",
                "expense claim",
                "expense report",
                "invoice",
                "vendor payment",
                "payment processing",
                "payment approval",
                "purchase order",
                "accounts payable",
                "accounts receivable",
                "finance approval",
                "financial reconciliation",
                "billing discrepancy",
                "billing issue",
                "accounting issue",
            ),
            priority=85,
        ),
        # ---------------- IT SERVICE DESK ----------------
        RoutingRule(
            group="IT Service Desk",
            title="Password Reset or Account Access Issue",
            category="password_reset",
            subcategory="",
            phrases=(
                "password reset",
                "reset password",
                "forgot password",
                "forgot my password",
                "forgotten password",
                "password expired",
                "account locked",
                "locked account",
                "unlock account",
                "unlock my account",
                "cannot login",
                "can't login",
                "unable to login",
                "cannot log in",
                "can't log in",
                "unable to log in",
                "login failed",
                "sign in failed",
            ),
            priority=70,
            urgency=UrgencyLevel.MEDIUM,
        ),
        RoutingRule(
            group="IT Service Desk",
            title="General IT Support Request",
            category="inquiry",
            subcategory="",
            phrases=(
                "it support",
                "technical support",
                "help desk",
                "service desk",
                "computer troubleshooting",
                "general it issue",
                "it assistance",
                "technical assistance",
            ),
            priority=40,
        ),
    )

    # ========================================================
    # Helpers
    # ========================================================

    def _build_response(
        self,
        prediction: IncidentPrediction,
    ) -> AIProviderResponse:
        return AIProviderResponse(
            prediction=prediction,
            provider=AIProviderType.RULE_ENGINE,
            model="rule-engine",
        )

    def _normalize(self, value: str) -> str:
        """Normalize punctuation, spacing and case."""
        value = value.lower()
        value = re.sub(r"[^a-z0-9]+", " ", value)
        return re.sub(r"\s+", " ", value).strip()

    def _matches(self, text: str, phrase: str) -> bool:
        """
        Match whole phrases rather than substrings.

        Example:
        'vpn' matches 'VPN not working',
        but 'ram' does not match 'program'.
        """
        normalized_phrase = self._normalize(phrase)
        return f" {normalized_phrase} " in f" {text} "

    def _find_best_rule(self, text: str) -> RoutingRule | None:
        """
        Choose the most specific matching rule.

        Priority is evaluated first, followed by phrase length.
        """
        best_rule = None
        best_score = (-1, -1)

        for rule in self.RULES:
            matching_phrases = [
                phrase for phrase in rule.phrases if self._matches(text, phrase)
            ]

            if not matching_phrases:
                continue

            longest_match = max(
                len(self._normalize(phrase).split()) for phrase in matching_phrases
            )

            score = (rule.priority, longest_match)

            if score > best_score:
                best_score = score
                best_rule = rule

        return best_rule

    def _calculate_confidence(
        self,
        rule: RoutingRule | None,
    ) -> float:
        """
        Heuristic routing confidence, not a calibrated
        probability of classification correctness.
        """
        if rule is None:
            return 0.50

        if rule.priority >= 90:
            return 0.80

        if rule.priority >= 80:
            return 0.75

        if rule.priority >= 70:
            return 0.70

        return 0.60

    # ========================================================
    # Public API
    # ========================================================

    def predict(
        self,
        request: AIProviderRequest,
    ) -> AIProviderResponse:
        """
        Predict incident fields using deterministic rules.
        """

        issue = request.issue.strip()
        text = self._normalize(issue)

        rule = self._find_best_rule(text)

        if rule is None:
            prediction = IncidentPrediction(
                short_description="General Support Request",
                description=issue,
                category="inquiry",
                subcategory="",
                impact=ImpactLevel.LOW,
                urgency=UrgencyLevel.LOW,
                assignment_group="IT Service Desk",
                confidence=0.50,
            )
        else:
            prediction = IncidentPrediction(
                short_description=rule.title,
                description=issue,
                category=rule.category,
                subcategory=rule.subcategory,
                impact=rule.impact,
                urgency=rule.urgency,
                assignment_group=rule.group,
                confidence=self._calculate_confidence(rule),
            )

        return self._build_response(prediction)

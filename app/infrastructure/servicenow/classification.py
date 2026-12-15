"""
ServiceNow Incident Classification Resolver

Purpose:
- Normalize AI-generated incident classifications.
- Validate category/subcategory dependencies.
- Convert display labels and known aliases to choice values.
- Apply safe fallbacks for unsupported classifications.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class IncidentClassification:
    category: str
    subcategory: str | None


class ServiceNowClassificationResolver:

    # Verified ServiceNow category/subcategory choices.
    CATEGORY_CHOICES = {
        "inquiry": {
            "antivirus": "antivirus",
            "email": "email",
            "internal application": "internal application",
        },
        "software": {
            "email": "email",
            "email client": "email",
            "outlook": "email",
            "operating system": "os",
            "os": "os",
        },
        "hardware": {
            "cpu": "cpu",
            "disk": "disk",
            "keyboard": "keyboard",
            "memory": "memory",
            "monitor": "monitor",
            "mouse": "mouse",
        },
        "network": {
            "dhcp": "dhcp",
            "dns": "dns",
            "ip address": "ip address",
            "vpn": "vpn",
            "wireless": "wireless",
            "wifi": "wireless",
            "wi-fi": "wireless",
        },
        "database": {
            "db2": "db2",
            "ms sql server": "sql server",
            "sql server": "sql server",
            "oracle": "oracle",
        },
        "password_reset": {},
    }

    CATEGORY_ALIASES = {
        "inquiry / help": "inquiry",
        "inquiry": "inquiry",
        "general": "inquiry",
        "help": "inquiry",
        "software": "software",
        "hardware": "hardware",
        "network": "network",
        "database": "database",
        "password reset": "password_reset",
        "password_reset": "password_reset",
    }

    @staticmethod
    def _normalize(value: str | None) -> str:
        """Normalize whitespace and case."""
        return " ".join((value or "").strip().lower().split())

    def resolve(
        self,
        category: str,
        subcategory: str | None,
    ) -> IncidentClassification:
        """
        Return a valid ServiceNow category/subcategory pair.
        """

        normalized_category = self._normalize(category)
        normalized_subcategory = self._normalize(subcategory)

        # Only map account-access classifications to password reset
        # when the subcategory explicitly indicates a reset.
        if normalized_category in {
            "user account",
            "access",
            "account access",
        } and normalized_subcategory in {
            "password reset",
            "password_reset",
        }:
            return IncidentClassification(
                category="password_reset",
                subcategory=None,
            )

        resolved_category = self.CATEGORY_ALIASES.get(
            normalized_category,
            "inquiry",
        )

        valid_subcategories = self.CATEGORY_CHOICES[resolved_category]

        resolved_subcategory = valid_subcategories.get(normalized_subcategory)

        return IncidentClassification(
            category=resolved_category,
            subcategory=resolved_subcategory,
        )

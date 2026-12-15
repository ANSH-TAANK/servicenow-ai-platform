"""
Incident Short Description Generator

Purpose:
- Preserve meaningful AI-generated incident titles.
- Apply standardized templates when necessary.
- Generate safe, readable fallback titles.
"""

import re

from app.domain.incident.templates import SHORT_DESCRIPTION_TEMPLATES

MAX_SHORT_DESCRIPTION_LENGTH = 80

GENERIC_TITLES = {
    "general it issue",
    "user access issue",
    "technical issue",
    "it issue",
    "unknown issue",
    "software application issue",
    "hardware issue",
    "network connectivity issue",
}


def _clean_text(value: str | None) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def _limit_length(value: str) -> str:
    if len(value) <= MAX_SHORT_DESCRIPTION_LENGTH:
        return value

    prefix = value[:MAX_SHORT_DESCRIPTION_LENGTH]

    if (
        len(value) > MAX_SHORT_DESCRIPTION_LENGTH
        and value[MAX_SHORT_DESCRIPTION_LENGTH] != " "
        and " " in prefix
    ):
        prefix = prefix.rsplit(" ", 1)[0]

    return prefix.rstrip(" .,;:-")


def generate_short_description(
    category: str,
    subcategory: str,
    description: str,
    ai_short_description: str | None = None,
) -> str:
    """
    Generate a concise ServiceNow incident title.

    Priority:
    1. Meaningful AI title
    2. Standardized business template
    3. Description-derived fallback
    """

    category = _clean_text(category).lower()
    subcategory = _clean_text(subcategory).lower()
    description = _clean_text(description)

    ai_title = _clean_text(ai_short_description)

    # Preserve a meaningful AI-generated title.
    if (
        ai_title
        and ai_title.lower().rstrip(".") not in GENERIC_TITLES
        and len(ai_title.split()) <= 12
    ):
        return _limit_length(ai_title)

    # Apply existing standardized business templates.
    template = SHORT_DESCRIPTION_TEMPLATES.get((category, subcategory))

    if template:
        return _limit_length(template)

    # Remove common introductory phrases.
    fallback = re.sub(
        r"^(the user|user reports|user reported|issue with|problem with)\s*:?\s*",
        "",
        description,
        flags=re.IGNORECASE,
    ).strip()

    # Prefer the first complete sentence.
    first_sentence = re.split(r"(?<=[.!?])\s+", fallback)[0]
    fallback = first_sentence or fallback

    return _limit_length(fallback) or "General IT Support Request"

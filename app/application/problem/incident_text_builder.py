"""
Incident Text Builder

Purpose:
- Prepare historical incident text for semantic embeddings.
- Preserve technical descriptions and resolution evidence.
- Normalize unnecessary whitespace.
- Handle missing or invalid text fields.
- Provide consistent text formatting across embedding providers.

This component does not call external AI providers
or modify ServiceNow records.
"""

import re


class IncidentTextBuilder:
    """Prepare incident text for semantic embedding generation."""

    # --------------------------------------------------------
    # Supported Incident Fields
    # --------------------------------------------------------

    TEXT_FIELDS = (
        ("short_description", "Short description"),
        ("description", "Description"),
        ("close_notes", "Resolution notes"),
    )

    # --------------------------------------------------------
    # Text Normalization
    # --------------------------------------------------------

    @staticmethod
    def _normalize_text(value: object) -> str:
        """Normalize whitespace while preserving technical content."""

        if not isinstance(value, str):
            return ""

        value = value.strip()

        if not value:
            return ""

        value = re.sub(r"\s+", " ", value)

        return value.strip()

    # --------------------------------------------------------
    # Individual Incident Text
    # --------------------------------------------------------

    def build(self, incident: dict) -> str:
        """Build semantic text from available incident fields."""

        sections: list[str] = []

        for field, label in self.TEXT_FIELDS:

            value = self._normalize_text(incident.get(field))

            if not value:
                continue

            sections.append(f"{label}: {value}")

        return "\n\n".join(sections)

    # --------------------------------------------------------
    # Batch Incident Text Preparation
    # --------------------------------------------------------

    def build_batch(
        self,
        incidents: list[dict],
    ) -> list[str]:
        """Build semantic text while preserving incident order."""

        texts: list[str] = []

        for index, incident in enumerate(incidents):

            text = self.build(incident)

            if not text:
                raise ValueError(
                    "Incident at index " f"{index} contains no usable text."
                )

            texts.append(text)

        return texts

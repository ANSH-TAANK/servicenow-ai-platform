"""
Email Template Renderer

Purpose:
- Render HTML email templates.
- Replace template placeholders.
- Build complete email HTML.
"""

# Standard Library Imports
import re
from datetime import datetime
from html import escape
from pathlib import Path

# ============================================================
# Email Template Renderer
# ============================================================


_PLACEHOLDER = re.compile(r"\{\{\s*([A-Za-z_][A-Za-z0-9_]*)\s*\}\}")


class EmailTemplateRenderer:
    """
    Responsible for rendering HTML email templates.
    """

    def __init__(
        self,
    ) -> None:
        """
        Initialize the template renderer.
        """

        self._templates_directory = Path(__file__).parent / "templates"

    # ============================================================
    # Render Template
    # ============================================================

    def render(
        self,
        *,
        template: str,
        title: str,
        context: dict[str, str],
    ) -> str:
        """
        Render an email template.
        """

        # --------------------------------------------------------
        # Load Templates
        # --------------------------------------------------------

        base_html = self._load_template(
            "base.html",
        )

        content_html = self._load_template(
            template,
        )

        # --------------------------------------------------------
        # Replace Content Variables
        # --------------------------------------------------------

        content_html = self._replace_variables(
            content_html,
            context,
        )

        # --------------------------------------------------------
        # Build Final HTML
        # --------------------------------------------------------

        html = self._replace_variables(
            base_html,
            {
                "title": title,
                "content": content_html,
                "year": str(
                    datetime.now().year,
                ),
            },
            # Only the already-rendered, local HTML template is trusted markup.
            trusted_html_keys=frozenset({"content"}),
        )

        return html

    # ============================================================
    # Load Template
    # ============================================================

    def _load_template(
        self,
        template: str,
    ) -> str:
        """
        Load an HTML template.
        """

        return (self._templates_directory / template).read_text(
            encoding="utf-8",
        )

    # ============================================================
    # Replace Variables
    # ============================================================

    def _replace_variables(
        self,
        html: str,
        variables: dict[str, str],
        *,
        trusted_html_keys: frozenset[str] = frozenset(),
    ) -> str:
        """Escape template values and substitute once, never recursively."""
        def replace(match: re.Match[str]) -> str:
            key = match.group(1)
            if key not in variables:
                return match.group(0)
            value = str(variables[key])
            if key in trusted_html_keys:
                return value
            # Escape braces as well to preserve literal placeholder-like text.
            return escape(value, quote=True).replace("{", "&#123;").replace("}", "&#125;")

        return _PLACEHOLDER.sub(replace, html)

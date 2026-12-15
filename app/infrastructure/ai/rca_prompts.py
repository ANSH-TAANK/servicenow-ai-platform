"""
RCA Prompt Builder

Purpose:
- Build prompts for Root Cause Analysis.
- Analyse recurring incidents using historical evidence.
- Prevent unsupported root cause assumptions.
"""

import json

from app.domain.problem.entities import Problem


def build_rca_prompt(
    problem: Problem,
    incidents: list[dict],
) -> str:
    """Build an evidence-based RCA prompt."""

    incident_evidence = []

    for incident in incidents:
        incident_evidence.append(
            {
                "sys_id": incident.get("sys_id"),
                "number": incident.get("number"),
                "short_description": incident.get("short_description"),
                "description": incident.get("description"),
                "category": incident.get("category"),
                "close_code": incident.get("close_code"),
                "close_notes": incident.get("close_notes"),
                "work_notes": incident.get("work_notes"),
                "comments": incident.get("comments"),
                "resolved_at": incident.get("resolved_at"),
            }
        )

    evidence_json = json.dumps(
        incident_evidence,
        indent=2,
        ensure_ascii=False,
    )

    return f"""
You are an experienced IT Problem Management and Root Cause Analysis expert.

Your task is to analyse a recurring incident pattern and identify its
probable root cause using ONLY the supplied historical evidence.

PROBLEM CANDIDATE:

Short Description:
{problem.short_description}

Description:
{problem.description}

Supporting Incident Count:
{len(incidents)}

HISTORICAL INCIDENT EVIDENCE:

{evidence_json}

ANALYSIS RULES:

1. Identify common symptoms and recurring patterns.
2. Examine resolution notes, work notes and comments.
3. Distinguish symptoms from the actual root cause.
4. Do not invent causes, fixes, infrastructure details or events.
5. If evidence is insufficient, explicitly say so.
6. Recommend a workaround only when supported by evidence.
7. Recommend a permanent fix only when supported by evidence.
8. Include only incident sys_ids that support your conclusion.
9. Confidence must be between 0.0 and 1.0.
10. Low confidence must be used when evidence is incomplete.

RETURN ONLY VALID JSON.

Use exactly this schema:

{{
    "status": "completed",
    "outcome": "root_cause_identified",
    "root_cause": "Identified root cause or null",
    "cause_notes": "Evidence supporting the root cause",
    "workaround": "Evidence-based workaround or null",
    "fix_recommendation": "Evidence-based permanent fix or null",
    "confidence": 0.85,
    "evidence_incident_sys_ids": [
        "incident_sys_id"
    ]
}}

ALLOWED status VALUES:
- pending
- in_progress
- completed
- inconclusive

ALLOWED outcome VALUES:
- root_cause_identified
- workaround_identified
- insufficient_evidence
- no_recurring_pattern

IMPORTANT:
- Use null for unavailable text fields.
- Never fabricate incident sys_ids.
- If the root cause cannot be established, use
  outcome = "insufficient_evidence".
- If evidence supports a workaround but not a root cause,
  use outcome = "workaround_identified".
- Return no Markdown or additional explanation.
"""

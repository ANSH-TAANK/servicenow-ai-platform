"""
ServiceNow API Endpoints

Purpose:
- Store all ServiceNow REST API endpoint paths.
- Avoid hardcoded endpoint strings throughout the project.
"""

# API Base

API_BASE = "/api/now"

# Table API

TABLE_API = f"{API_BASE}/table"

# Incident

INCIDENT = f"{TABLE_API}/incident"


# Problem

PROBLEM = f"{TABLE_API}/problem"


# User

USER = f"{TABLE_API}/sys_user"

# Group

GROUP = f"{TABLE_API}/sys_user_group"

# Category (Future)

CATEGORY = f"{TABLE_API}/sys_choice"

# Approval Request

APPROVAL_REQUEST = f"{TABLE_API}/x_2108899_servic_0_approval_request"

# Incident Assignment Routing (Scripted REST API)

INCIDENT_ASSIGNMENT_ROUTING = (
    "/api/x_2108899_servic_0/incident_assignment_routing/resolve"
)

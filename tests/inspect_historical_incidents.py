import sys
from pathlib import Path

# Add project root to Python path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from app.api.dependencies.problem import get_problem_management_service

service = get_problem_management_service()

incidents = service._servicenow_service.get_historical_incidents(
    lookback_days=3650,
    batch_size=100,
)

print(f"\nTotal incidents retrieved: {len(incidents)}")

for incident in incidents:
    print("\n------------------------------")
    print("Number:", incident.get("number"))
    print("Description:", incident.get("short_description"))
    print("Category:", incident.get("category"))
    print("Subcategory:", incident.get("subcategory"))
    print("Configuration Item:", incident.get("cmdb_ci"))
    print("Business Service:", incident.get("business_service"))
    print("Resolution Notes:", incident.get("close_notes"))
    print("Problem ID:", incident.get("problem_id"))

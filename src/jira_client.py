import base64
import csv
import json
import os
import urllib.parse
import urllib.request
from typing import List, Dict


def load_defects_from_csv(csv_path: str) -> List[Dict[str, str]]:
    """Loads exported Jira defect logs from a local CSV file."""
    with open(csv_path, mode="r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def fetch_defects_from_jira_api() -> List[Dict[str, str]]:
    """
    Fetches live defects from Jira Cloud REST API v3 using Basic Auth.
    Requires JIRA_BASE_URL, JIRA_EMAIL, and JIRA_API_TOKEN in environment.
    """
    base_url = os.getenv("JIRA_BASE_URL", "").rstrip("/")
    email = os.getenv("JIRA_EMAIL", "")
    token = os.getenv("JIRA_API_TOKEN", "")
    jql = os.getenv("JIRA_JQL", "issuetype = Bug ORDER BY created DESC")

    if not base_url or not email or not token:
        raise ValueError("Missing Jira REST API credentials in environment variables.")

    auth_bytes = base64.b64encode(f"{email}:{token}".encode("utf-8")).decode("utf-8")
    query = urllib.parse.urlencode({"jql": jql, "maxResults": 100})
    url = f"{base_url}/rest/api/3/search?{query}"

    req = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Basic {auth_bytes}",
            "Accept": "application/json",
        },
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    defects = []
    for issue in data.get("issues", []):
        fields = issue.get("fields", {})
        components = fields.get("components") or []
        defects.append({
            "defect_id": issue.get("key", "UNKNOWN"),
            "summary": fields.get("summary", ""),
            "component": components[0]["name"] if components else "Unassigned",
            "severity": (fields.get("priority") or {}).get("name", "Medium"),
            "priority": (fields.get("priority") or {}).get("name", "P2"),
            "status": (fields.get("status") or {}).get("name", "Open"),
            "environment": "UAT",
            "root_cause_category": "Unclassified",
            "sprint": "Active",
            "reopened_count": "0",
        })
    return defects

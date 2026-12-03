import json
import os
from datetime import datetime, timedelta, timezone
import requests

DATA_FILE = "permits.json"

# City of Orlando Open Data (Socrata API - Permit Applications)
ORLANDO_OPEN_DATA_URL = "https://data.cityoforlando.net/resource/ryhf-m453.json"


def load_existing():
    if not os.path.exists(DATA_FILE):
        return []
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return []


def fetch_universal_orlando(days_back=180):
    """Pulls Universal Orlando permit applications from the past 6 months using Socrata full-text search."""
    results = []
    cutoff_date = (datetime.now(timezone.utc) - timedelta(days=days_back)).strftime("%Y-%m-%d")

    # Use Socrata '$q' full-text search so we don't depend on exact column names
    search_terms = ["UNIVERSAL", "EPIC UNIVERSE", "DESTINATION PKWY"]
    raw_rows_by_id = {}

    for term in search_terms:
        params = {
            "$q": term,
            "$limit": 200
        }
        try:
            resp = requests.get(ORLANDO_OPEN_DATA_URL, params=params, timeout=25)
            resp.raise_for_status()
            rows = resp.json()
            print(f"Query '{term}' returned {len(rows)} rows.")
            for row in rows:
                pid = (
                    row.get("permit_number")
                    or row.get("application_number")
                    or row.get("permit_no")
                    or row.get("id")
                )
                if pid:
                    raw_rows_by_id[str(pid)] = row
        except Exception as e:
            print(f"Warning on query '{term}': {e}")

    for permit_id, row in raw_rows_by_id.items():
        raw_date = (
            row.get("application_date")
            or row.get("issue_date")
            or row.get("issued_date")
            or row.get("coc_date")
            or ""
        )[:10]

        if not raw_date:
            raw_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")

        # Keep records from the last 6 months
        if raw_date < cutoff_date:
            continue

        address = (
            row.get("permit_address")
            or row.get("address")
            or row.get("site_address")
            or "Universal Orlando Resort"
        )
        owner = (
            row.get("property_owner_name")
            or row.get("parcel_owner_name")
            or row.get("applicant_name")
            or ""
        )
        work_desc = (
            row.get("work_description")
            or row.get("description")
            or row.get("project_name")
            or row.get("permit_type")
            or "Universal Construction Filing"
        )
        contractor = (
            row.get("contractor_name")
            or row.get("contractor")
            or owner
            or "Universal City Development"
        )

        # Verify it is actually related to Universal / theme park property
        combined_text = f"{address} {owner} {work_desc}".upper()
        if not any(k in combined_text for k in ["UNIVERSAL", "EPIC", "DESTINATION PKWY", "ADVENTURE WAY", "HOLLYWOOD WAY", "TURKEY LAKE"]):
            continue

        location_label = "Universal Orlando Resort"
        if "EPIC" in combined_text or "DESTINATION" in combined_text or "KIRKMAN" in combined_text:
            location_label = "Epic Universe / South Campus"
        elif "ISLANDS" in combined_text:
            location_label = "Islands of Adventure"
        elif "VOLCANO" in combined_text:
            location_label = "Volcano Bay"
        elif "CITYWALK" in combined_text:
            location_label = "Universal CityWalk"

        results.append({
            "permit_id": permit_id,
            "resort": "Universal",
            "date_filed": raw_date,
            "title": str(work_desc).strip().title(),
            "location": location_label,
            "contractor": str(contractor).strip().title(),
            "source_url": "https://data.cityoforlando.net/Permitting/Permit-Applications/ryhf-m453"
        })

    print(f"Filtered to {len(results)} Universal permits from the past {days_back} days.")
    return results


def merge_and_save(existing, incoming):
    seen_ids = {item["permit_id"] for item in existing}
    added = 0

    for permit in incoming:
        if permit["permit_id"] not in seen_ids:
            existing.insert(0, permit)
            seen_ids.add(permit["permit_id"])
            added += 1

    existing.sort(key=lambda x: x.get("date_filed", ""), reverse=True)

    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(existing, f, indent=2)

    print(f"Finished update: {added} new permits added. Total stored: {len(existing)}.")


if __name__ == "__main__":
    current = load_existing()
    fresh = fetch_universal_orlando(days_back=180)
    merge_and_save(current, fresh)

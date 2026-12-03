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
    """Pulls Universal Orlando permit applications from the past 6 months to today."""
    results = []
    cutoff_date = (datetime.now(timezone.utc) - timedelta(days=days_back)).strftime("%Y-%m-%dT00:00:00")

    # Query broad theme park keywords/addresses in City of Orlando data over the past 6 months
    where_clause = (
        f"application_date >= '{cutoff_date}' AND ("
        "upper(applicant_name) like '%UNIVERSAL%' OR "
        "upper(property_owner) like '%UNIVERSAL%' OR "
        "upper(address) like '%UNIVERSAL%' OR "
        "upper(address) like '%DESTINATION PKWY%' OR "
        "upper(address) like '%ADVENTURE WAY%')"
    )

    params = {
        "$where": where_clause,
        "$order": "application_date DESC",
        "$limit": 200
    }

    try:
        resp = requests.get(ORLANDO_OPEN_DATA_URL, params=params, timeout=25)
        resp.raise_for_status()
        rows = resp.json()
        print(f"City of Orlando API returned {len(rows)} rows since {cutoff_date[:10]}.")

        for row in rows:
            permit_id = row.get("permit_number") or row.get("application_number")
            if not permit_id:
                continue

            raw_date = (row.get("application_date") or "")[:10]
            if not raw_date:
                raw_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")

            work_desc = (
                row.get("work_description")
                or row.get("project_name")
                or row.get("permit_type")
                or "Universal Construction Filing"
            )
            address = row.get("address") or "Universal Orlando Resort"
            contractor = (
                row.get("contractor_name")
                or row.get("applicant_name")
                or "Universal City Development"
            )

            location_label = "Universal Orlando Resort"
            upper_addr = address.upper()
            upper_desc = work_desc.upper()
            if "EPIC" in upper_desc or "DESTINATION" in upper_addr or "KIRKMAN" in upper_addr:
                location_label = "Epic Universe / South Campus"
            elif "ISLANDS" in upper_desc:
                location_label = "Islands of Adventure"
            elif "VOLCANO" in upper_desc:
                location_label = "Volcano Bay"
            elif "CITYWALK" in upper_desc:
                location_label = "Universal CityWalk"

            results.append({
                "permit_id": str(permit_id),
                "resort": "Universal",
                "date_filed": raw_date,
                "title": work_desc.strip().title(),
                "location": location_label,
                "contractor": contractor.strip().title(),
                "source_url": "https://data.cityoforlando.net/Permitting/Permit-Applications/ryhf-m453"
            })
    except Exception as e:
        print(f"City of Orlando fetch error: {e}")
        if hasattr(e, "response") and e.response is not None:
            print(f"Response details: {e.response.text[:300]}")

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

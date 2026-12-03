import json
import os
from datetime import datetime, timezone
import requests

DATA_FILE = os.path.join("docs", "permits.json")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; OrlandoPermitTracker/1.0)"
}


def load_existing_permits():
    if not os.path.exists(DATA_FILE):
        return []
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return []


def fetch_sfwmd_permits():
    """
    Example collector querying South Florida Water Management District (SFWMD)
    or public ePermitting endpoints for Disney / Universal keywords.
    Replace or expand with CFTOD / Orange County Comptroller / City of Orlando parsers.
    """
    results = []
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    # Example structured check against SFWMD / public search endpoints
    search_targets = [
        {
            "resort": "Disney",
            "keyword": "Walt Disney Parks and Resorts",
            "default_location": "Walt Disney World Resort",
            "source_url": "https://sfwmd.gov"
        },
        {
            "resort": "Universal",
            "keyword": "Universal City Development Partners",
            "default_location": "Universal Orlando Resort",
            "source_url": "https://orlando.gov"
        }
    ]

    for target in search_targets:
        try:
            # Placeholder HTTP check to verify portal reachability.
            # Swap in the specific portal POST/GET query payload once inspected in DevTools.
            resp = requests.get(target["source_url"], headers=HEADERS, timeout=15)
            if resp.status_code == 200:
                print(f"Checked {target['resort']} portal ({resp.status_code}) on {today}")
        except requests.RequestException as exc:
            print(f"Warning: Could not reach {target['source_url']}: {exc}")

    return results


def merge_and_save(existing, incoming):
    seen_ids = {item["permit_id"] for item in existing}
    added_count = 0

    for permit in incoming:
        if permit["permit_id"] not in seen_ids:
            existing.insert(0, permit)
            seen_ids.add(permit["permit_id"])
            added_count += 1

    # Sort newest date_filed first
    existing.sort(key=lambda x: x.get("date_filed", ""), reverse=True)

    os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(existing, f, indent=2)

    print(f"Done. Added {added_count} new permits. Total stored: {len(existing)}.")


if __name__ == "__main__":
    current_permits = load_existing_permits()
    new_permits = fetch_sfwmd_permits()
    merge_and_save(current_permits, new_permits)


"""
extract_football_data.py
Extracts a single FIFA World Cup data type (matches, teams, or standings)
from the football-data.org API and writes it as an NDJSON file.

Usage:
    python extract_football_data.py matches
    python extract_football_data.py teams
    python extract_football_data.py standings
"""

import json
import logging
import sys
from datetime import datetime, timezone

import requests

sys.path.append(str(__file__.rsplit("scripts", 1)[0] + "config"))
from config import (
    FOOTBALL_API_TOKEN,
    FOOTBALL_API_BASE_URL,
    COMPETITION_CODE,
    RAW_DATA_DIR,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)


def fetch_endpoint(subresource: str) -> dict:
    """
    Calls a given football-data.org subresource for the configured competition.
    Returns parsed JSON.
    """
    url = f"{FOOTBALL_API_BASE_URL}/competitions/{COMPETITION_CODE}/{subresource}"
    headers = {"X-Auth-Token": FOOTBALL_API_TOKEN}

    logger.info(f"Requesting {subresource} for competition: {COMPETITION_CODE}")
    response = requests.get(url, headers=headers, timeout=30)
    response.raise_for_status()

    return response.json()


def write_ndjson(records: list, output_path) -> None:
    """
    Writes a list of dictionaries to a file in NDJSON format.
    """
    with open(output_path, "w", encoding="utf-8") as f:
        for record in records:
            f.write(json.dumps(record) + "\n")


def flatten_standings(standings_response: dict) -> list:
    """
    The Standings endpoint nests teams inside groups inside a 'standings' array.
    This flattens it into one row per team, with the group name attached.
    """
    rows = []
    for group_block in standings_response.get("standings", []):
        group_name = group_block.get("group")
        for entry in group_block.get("table", []):
            entry_with_group = dict(entry)
            entry_with_group["group"] = group_name
            rows.append(entry_with_group)
    return rows


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("matches", "teams", "standings"):
        logger.error("Usage: python extract_football_data.py <matches|teams|standings>")
        sys.exit(1)

    endpoint_name = sys.argv[1]
    RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    try:
        data = fetch_endpoint(endpoint_name)
    except requests.exceptions.RequestException as e:
        logger.error(f"API request failed for {endpoint_name}: {e}")
        sys.exit(1)

    if endpoint_name == "matches":
        records = data.get("matches", [])
    elif endpoint_name == "teams":
        records = data.get("teams", [])
    else:  # standings
        records = flatten_standings(data)

    logger.info(f"Retrieved {len(records)} {endpoint_name} records.")

    output_file = RAW_DATA_DIR / f"worldcup_{endpoint_name}_{timestamp}.ndjson"
    write_ndjson(records, output_file)
    logger.info(f"{endpoint_name} written to: {output_file}")

    print(output_file)


if __name__ == "__main__":
    main()
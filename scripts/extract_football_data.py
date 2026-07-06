"""
extract_football_data.py
Extracts FIFA World Cup match data from the football-data.org API
and writes each match as one line of NDJSON to a local raw data file.

This script performs only the "Extract" step of our ELT pipeline:
it does not clean, transform, or reshape the data.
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


def fetch_matches(competition_code: str) -> dict:
    """
    Calls the football-data.org Matches subresource for a given competition.
    Returns the parsed JSON response as a Python dictionary.
    """
    url = f"{FOOTBALL_API_BASE_URL}/competitions/{competition_code}/matches"
    headers = {"X-Auth-Token": FOOTBALL_API_TOKEN}

    logger.info(f"Requesting matches for competition: {competition_code}")
    response = requests.get(url, headers=headers, timeout=30)
    response.raise_for_status()

    return response.json()


def write_ndjson(matches: list, output_path) -> None:
    """
    Writes a list of match dictionaries to a file in NDJSON format
    (one JSON object per line) — directly loadable into BigQuery.
    """
    with open(output_path, "w", encoding="utf-8") as f:
        for match in matches:
            f.write(json.dumps(match) + "\n")


def main():
    RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)

    try:
        data = fetch_matches(COMPETITION_CODE)
    except requests.exceptions.RequestException as e:
        logger.error(f"API request failed: {e}")
        sys.exit(1)

    matches = data.get("matches", [])
    logger.info(f"Retrieved {len(matches)} matches.")

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    output_file = RAW_DATA_DIR / f"wc_matches_{timestamp}.ndjson"

    write_ndjson(matches, output_file)
    logger.info(f"Raw data written to: {output_file}")
    print(output_file)


if __name__ == "__main__":
    main()
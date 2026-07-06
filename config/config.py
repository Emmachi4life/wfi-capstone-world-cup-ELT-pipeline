"""
config.py
Centralized configuration for the WFI_CAPSTONE project.
Loads private information from .env and defines constants shared across scripts.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load variables from the .env file into the environment
load_dotenv()

# API Configuration 
FOOTBALL_API_TOKEN = os.getenv("FOOTBALL_API_TOKEN")
FOOTBALL_API_BASE_URL = "https://api.football-data.org/v4"
COMPETITION_CODE = "WC"  # FIFA World Cup, confirmed via live API test in Phase 3

# Rate Limiting
# football-data.org free tier: 10 requests/minute (based on official docs)
MAX_REQUESTS_PER_MINUTE = 10
SECONDS_BETWEEN_REQUESTS = 60 / MAX_REQUESTS_PER_MINUTE  # 6 seconds

# File Paths 
PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"

# Fail fast if the token is missing
if not FOOTBALL_API_TOKEN:
    raise ValueError(
        "FOOTBALL_API_TOKEN not found. Check that your .env file exists "
        "and contains FOOTBALL_API_TOKEN=your_token_here."
    )

# GCS Configuration 
GCS_BUCKET_NAME = "wfi-capstone-raw-data"
"""Shared paths and reproducible pipeline settings."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DATA_DIR = PROJECT_ROOT / "crm_lifecycle_etl" / "data" / "raw"
OUTPUT_DIR = PROJECT_ROOT / "outputs"
DATABASE_PATH = OUTPUT_DIR / "crm_lifecycle.sqlite"
ANALYTICS_SQL_PATH = PROJECT_ROOT / "sql" / "analytics.sql"
AS_OF_DATE = "2026-11-16"
RULES_VERSION = "1.0"

DATASETS = {
    "leads": "leads.csv",
    "activities": "activities.csv",
    "opportunities": "opportunities.csv",
    "orders": "orders.csv",
    "tickets": "tickets.csv",
}

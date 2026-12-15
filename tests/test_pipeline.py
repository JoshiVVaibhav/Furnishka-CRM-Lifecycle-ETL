import sqlite3

import pandas as pd

from src.main import run_pipeline


def _write_source_files(data_dir):
    data_dir.mkdir()
    records = {
        "leads": [
            {
                "lead_id": "L1",
                "first_name": "A",
                "last_name": "Person",
                "email": "PERSON@example.com",
                "phone": "+1 (212) 555-0101",
                "company": "Example Co",
                "company_size": "50",
                "industry": "Software",
                "country": "US",
                "source": "Referral",
                "lead_status": "Qualified",
                "created_date": "2026-11-01",
                "owner": "",
            }
        ],
        "activities": [
            {
                "activity_id": "A1",
                "lead_id": "L1",
                "activity_type": "Meeting",
                "activity_date": "2026-11-10",
            }
        ],
        "opportunities": [],
        "orders": [],
        "tickets": [],
    }
    columns = {
        "leads": [
            "lead_id", "first_name", "last_name", "email", "phone", "company",
            "company_size", "industry", "country", "source", "lead_status",
            "created_date", "owner",
        ],
        "activities": ["activity_id", "lead_id", "activity_type", "activity_date"],
        "opportunities": ["opp_id", "lead_id", "stage", "amount", "close_date"],
        "orders": [
            "order_id", "lead_id", "order_date", "amount", "contract_end_date"
        ],
        "tickets": ["ticket_id", "lead_id", "opened_date", "status", "severity"],
    }
    for name, filename in (
        ("leads", "leads.csv"),
        ("activities", "activities.csv"),
        ("opportunities", "opportunities.csv"),
        ("orders", "orders.csv"),
        ("tickets", "tickets.csv"),
    ):
        pd.DataFrame(records[name], columns=columns[name]).to_csv(
            data_dir / filename, index=False
        )


def test_pipeline_is_idempotent_and_preserves_foreign_keys(tmp_path):
    data_dir = tmp_path / "raw"
    output_dir = tmp_path / "outputs"
    database = output_dir / "crm_lifecycle.sqlite"
    _write_source_files(data_dir)

    first = run_pipeline(data_dir, output_dir)
    second = run_pipeline(data_dir, output_dir)

    assert first["loaded"] == second["loaded"]
    assert first["loaded"] == {
        "leads": 1,
        "activities": 1,
        "opportunities": 0,
        "orders": 0,
        "tickets": 0,
    }
    with sqlite3.connect(database) as connection:
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
        assert connection.execute("SELECT COUNT(*) FROM leads").fetchone()[0] == 1
        assert connection.execute("SELECT COUNT(*) FROM activities").fetchone()[0] == 1
    assert (output_dir / "quarantine.csv").is_file()
    assert (output_dir / "team_queues" / "inside_sales.csv").is_file()
    assert (output_dir / "analytics_results" / "lifecycle_stage_counts.csv").is_file()

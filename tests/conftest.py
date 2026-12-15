import pandas as pd
import pytest


@pytest.fixture
def valid_frames():
    return {
        "leads": pd.DataFrame(
            [
                {
                    "lead_id": "L1",
                    "first_name": "A",
                    "last_name": "Person",
                    "email": "person@example.com",
                    "phone": "+12125550101",
                    "company": "Example",
                    "company_size": 50,
                    "industry": "Software",
                    "country": "United States",
                    "source": "Referral",
                    "lead_status": "New",
                    "created_date": pd.Timestamp("2026-11-01"),
                    "owner": "",
                }
            ]
        ),
        "activities": pd.DataFrame(
            columns=["activity_id", "lead_id", "activity_type", "activity_date"]
        ).astype({"activity_date": "datetime64[ns]"}),
        "opportunities": pd.DataFrame(
            columns=["opp_id", "lead_id", "stage", "amount", "close_date"]
        ).astype({"amount": "float64", "close_date": "datetime64[ns]"}),
        "orders": pd.DataFrame(
            columns=[
                "order_id", "lead_id", "order_date", "amount", "contract_end_date"
            ]
        ).astype(
            {
                "order_date": "datetime64[ns]",
                "amount": "float64",
                "contract_end_date": "datetime64[ns]",
            }
        ),
        "tickets": pd.DataFrame(
            columns=["ticket_id", "lead_id", "opened_date", "status", "severity"]
        ).astype({"opened_date": "datetime64[ns]"}),
    }

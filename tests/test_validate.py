import pandas as pd

from src.transform import transform_data
from src.validate import validate_data


def test_quarantine_records_all_applicable_reasons_and_duplicate_keys():
    source = {
        "leads": pd.DataFrame(
            [
                {
                    "lead_id": "L1",
                    "email": "bad-email",
                    "phone": "12345",
                    "created_date": "2026-11-01",
                    "lead_status": "New",
                    "company_size": "12",
                },
                {
                    "lead_id": "L1",
                    "email": "also-bad",
                    "phone": "",
                    "created_date": "not-a-date",
                    "lead_status": "New",
                    "company_size": "12",
                },
            ]
        ),
        "activities": pd.DataFrame(
            [
                {
                    "activity_id": "A1",
                    "lead_id": "L1",
                    "activity_date": "2026-11-01",
                    "activity_type": "Meeting",
                }
            ]
        ),
        "opportunities": pd.DataFrame(
            columns=["opp_id", "lead_id", "amount", "close_date", "stage"]
        ),
        "orders": pd.DataFrame(
            columns=["order_id", "lead_id", "amount", "order_date", "contract_end_date"]
        ),
        "tickets": pd.DataFrame(
            columns=["ticket_id", "lead_id", "opened_date", "status", "severity"]
        ),
    }

    valid, quarantine = validate_data(transform_data(source))

    rejected_leads = quarantine.loc[quarantine["source_dataset"].eq("leads")]
    assert len(valid["leads"]) == 0
    assert len(rejected_leads) == 2
    duplicate_count = rejected_leads["quarantine_reason"].str.contains(
        "Duplicate lead_id"
    ).sum()
    assert duplicate_count == 1
    assert rejected_leads["quarantine_reason"].str.contains("Invalid email").all()
    assert "Invalid phone" in rejected_leads.iloc[0]["quarantine_reason"]
    assert "Invalid created_date" in rejected_leads.iloc[1]["quarantine_reason"]
    assert "bad-email" in rejected_leads.iloc[0]["raw_email"]

    activity_reason = quarantine.loc[
        quarantine["source_dataset"].eq("activities"), "quarantine_reason"
    ].iloc[0]
    assert "Lead ID not found in valid leads" in activity_reason


def test_duplicate_later_row_is_quarantined_and_children_stay_attached(valid_frames):
    frames = {name: frame.copy() for name, frame in valid_frames.items()}
    duplicate = frames["leads"].iloc[0].copy()
    duplicate["first_name"] = "Duplicate"
    frames["leads"] = pd.concat(
        [frames["leads"], pd.DataFrame([duplicate])], ignore_index=True
    )
    frames["activities"] = pd.DataFrame(
        [
            {
                "activity_id": "A1",
                "lead_id": "L1",
                "activity_type": "Meeting",
                "activity_date": "2026-11-10",
            }
        ]
    )

    valid, quarantine = validate_data(transform_data(frames))

    assert valid["leads"]["lead_id"].tolist() == ["L1"]
    assert valid["activities"]["lead_id"].tolist() == ["L1"]
    duplicate_reason = quarantine.loc[
        quarantine["source_dataset"].eq("leads"), "quarantine_reason"
    ].iloc[0]
    assert "Duplicate lead_id" in duplicate_reason


def test_future_activity_is_quarantined_against_fixed_assignment_date(valid_frames):
    frames = {name: frame.copy() for name, frame in valid_frames.items()}
    frames["activities"] = pd.DataFrame(
        [
            {
                "activity_id": "A1",
                "lead_id": "L1",
                "activity_type": "Meeting",
                "activity_date": "2026-11-17",
            }
        ]
    )

    _, quarantine = validate_data(transform_data(frames))

    assert "Future activity_date" in quarantine.iloc[0]["quarantine_reason"]


def test_missing_optional_phone_does_not_fail_validation(valid_frames):
    frames = {name: frame.copy() for name, frame in valid_frames.items()}
    frames["leads"].loc[0, "phone"] = pd.NA

    valid, quarantine = validate_data(transform_data(frames))

    assert len(valid["leads"]) == 1
    assert quarantine.empty


def test_future_contract_end_is_valid_but_future_order_date_is_not(valid_frames):
    frames = {name: frame.copy() for name, frame in valid_frames.items()}
    frames["orders"] = pd.DataFrame(
        [
            {
                "order_id": "O1",
                "lead_id": "L1",
                "order_date": "2026-11-01",
                "amount": "$1,000",
                "contract_end_date": "2027-01-30",
            },
            {
                "order_id": "O2",
                "lead_id": "L1",
                "order_date": "2026-11-17",
                "amount": "$1,000",
                "contract_end_date": "2027-02-01",
            },
        ]
    )

    valid, quarantine = validate_data(transform_data(frames))

    assert valid["orders"]["order_id"].tolist() == ["O1"]
    assert "Future order_date" in quarantine.iloc[0]["quarantine_reason"]


def test_invalid_amount_and_non_numeric_company_size_have_reasons(valid_frames):
    frames = {name: frame.copy() for name, frame in valid_frames.items()}
    frames["leads"]["company_size"] = frames["leads"]["company_size"].astype("string")
    frames["leads"].loc[0, "company_size"] = "many"
    frames["orders"] = pd.DataFrame(
        [
            {
                "order_id": "O1",
                "lead_id": "L1",
                "order_date": "2026-11-01",
                "amount": "not-money",
                "contract_end_date": "2027-11-01",
            }
        ]
    )

    _, quarantine = validate_data(transform_data(frames))

    lead_reason = quarantine.loc[
        quarantine["source_dataset"].eq("leads"), "quarantine_reason"
    ].iloc[0]
    order_reason = quarantine.loc[
        quarantine["source_dataset"].eq("orders"), "quarantine_reason"
    ].iloc[0]
    assert "Invalid company_size" in lead_reason
    assert "Invalid amount" in order_reason

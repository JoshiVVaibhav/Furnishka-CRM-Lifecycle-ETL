import pandas as pd

from src.transform import transform_data


def test_normalizes_text_country_status_email_phone_and_keeps_source_values():
    source = {
        "leads": pd.DataFrame(
            [
                {
                    "lead_id": " L1 ",
                    "email": " PERSON@EXAMPLE.COM ",
                    "phone": " +1 (212) 555-0101 ",
                    "country": " us ",
                    "lead_status": " qualified ",
                    "created_date": "2026-06-02",
                    "company_size": "50",
                }
            ]
        )
    }

    result = transform_data(source)["leads"].iloc[0]

    assert result["lead_id"] == "L1"
    assert result["email"] == "person@example.com"
    assert result["phone"] == "+12125550101"
    assert result["country"] == "United States"
    assert result["lead_status"] == "Qualified"
    assert result["created_date"] == pd.Timestamp("2026-06-02")
    assert result["raw_email"] == " PERSON@EXAMPLE.COM "


def test_parses_mixed_dates_and_currency_amounts():
    source = {
        "orders": pd.DataFrame(
            [
                {
                    "order_id": "O1",
                    "lead_id": "L1",
                    "order_date": "03-Jan-2026",
                    "amount": "$60,000",
                    "contract_end_date": "03/01/2027",
                }
            ]
        )
    }

    row = transform_data(source)["orders"].iloc[0]

    assert row["order_date"] == pd.Timestamp("2026-01-03")
    assert row["contract_end_date"] == pd.Timestamp("2027-01-03")
    assert row["amount"] == 60000
    assert row["raw_amount"] == "$60,000"


def test_unparseable_date_and_amount_become_missing_values():
    source = {
        "opportunities": pd.DataFrame(
            [
                {
                    "opp_id": "P1",
                    "lead_id": "L1",
                    "stage": "Proposal",
                    "amount": "$not-money",
                    "close_date": "not-a-date",
                }
            ]
        )
    }

    row = transform_data(source)["opportunities"].iloc[0]
    assert pd.isna(row["amount"])
    assert pd.isna(row["close_date"])

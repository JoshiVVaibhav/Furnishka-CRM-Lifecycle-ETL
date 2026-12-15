import pandas as pd

from src.routing import TEAMS, route_leads


def test_customer_support_issue_precedes_renewal_and_routes_once():
    leads = pd.DataFrame(
        [
            {
                "lead_id": "L1",
                "company_size": 100,
                "lead_status": "Qualified",
                "created_date": pd.Timestamp("2026-01-01"),
                "score": 90,
            }
        ]
    )
    empty_opportunities = pd.DataFrame(
        columns=["lead_id", "stage", "amount"]
    )
    orders = pd.DataFrame(
        [
            {
                "lead_id": "L1",
                "order_date": pd.Timestamp("2025-01-01"),
                "contract_end_date": pd.Timestamp("2026-12-01"),
            }
        ]
    )
    tickets = pd.DataFrame(
        [
            {
                "lead_id": "L1",
                "status": "Escalated",
                "severity": "High",
            }
        ]
    )

    routed = route_leads(
        leads, empty_opportunities, orders, tickets, "2026-11-16"
    )

    assert len(routed) == 1
    assert routed.iloc[0]["lifecycle_stage"] == "Service"
    assert routed.iloc[0]["team"] == "Service"
    assert routed.iloc[0]["priority"] == "High"
    assert routed.iloc[0]["routing_reason"]
    assert routed["team"].isin(TEAMS).all()


def test_each_valid_lead_has_exactly_one_assigned_team(valid_frames):
    leads = valid_frames["leads"].copy()
    second_lead = leads.iloc[0].copy()
    second_lead["lead_id"] = "L2"
    second_lead["lead_status"] = "New"
    second_lead["created_date"] = pd.Timestamp("2026-11-15")
    leads = pd.concat([leads, pd.DataFrame([second_lead])], ignore_index=True)
    leads["score"] = [65, 0]

    routed = route_leads(
        leads,
        valid_frames["opportunities"],
        valid_frames["orders"],
        valid_frames["tickets"],
        "2026-11-16",
    )

    assert routed["lead_id"].is_unique
    assert routed["team"].notna().all()
    assert routed["team"].isin(TEAMS).all()
    assert routed.groupby("lead_id")["team"].nunique().eq(1).all()


def test_latest_order_controls_renewal_window(valid_frames):
    leads = valid_frames["leads"].copy()
    leads["score"] = 0
    orders = pd.DataFrame(
        [
            {
                "lead_id": "L1",
                "order_date": pd.Timestamp("2025-11-01"),
                "contract_end_date": pd.Timestamp("2026-12-01"),
            },
            {
                "lead_id": "L1",
                "order_date": pd.Timestamp("2026-11-01"),
                "contract_end_date": pd.Timestamp("2027-10-01"),
            },
        ]
    )

    routed = route_leads(
        leads,
        valid_frames["opportunities"],
        orders,
        valid_frames["tickets"],
        "2026-11-16",
    )

    assert routed.iloc[0]["lifecycle_stage"] == "Onboarding"
    assert routed.iloc[0]["team"] == "Customer Success"

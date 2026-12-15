"""Deterministic lifecycle stage, team and priority assignment."""

import pandas as pd

TEAMS = (
    "Inside Sales",
    "Enterprise Sales",
    "Customer Success",
    "Service",
    "Renewals",
    "Win-back",
    "Account Management",
    "Marketing Nurture",
    "Reactivation",
)
ACTIVE_TICKET_STATUSES = {"Open", "Pending", "Escalated"}


def route_leads(
    leads: pd.DataFrame,
    opportunities: pd.DataFrame,
    orders: pd.DataFrame,
    tickets: pd.DataFrame,
    as_of_date: str,
) -> pd.DataFrame:
    """Assign exactly one lifecycle route to every valid lead.

    Precedence: support risk, renewal, expired contract, onboarding/account
    management, active opportunity, qualified/high-score prospect, nurture.
    """
    as_of = pd.Timestamp(as_of_date)
    routed = leads.copy()
    route_columns = [
        "lifecycle_stage", "team", "score", "priority", "routing_reason"
    ]
    if routed.empty:
        for column in route_columns:
            routed[column] = pd.Series(dtype="object")
        return routed

    open_tickets = tickets.loc[
        tickets["status"].isin(ACTIVE_TICKET_STATUSES)
        & tickets["severity"].eq("High")
    ]
    service_ids = set(open_tickets["lead_id"])

    # Use the latest purchase so an older contract does not trigger a false renewal.
    latest_orders = (
        orders.sort_values(["order_date", "contract_end_date"])
        .drop_duplicates("lead_id", keep="last")
        .set_index("lead_id")
    )
    due_orders = latest_orders.loc[
        (latest_orders["contract_end_date"] >= as_of)
        & (latest_orders["contract_end_date"] <= as_of + pd.Timedelta(days=90))
    ]
    due_ids = set(due_orders.index)
    due_soon_ids = set(
        due_orders.loc[
            due_orders["contract_end_date"] <= as_of + pd.Timedelta(days=30)
        ].index
    )

    expired_ids = set(
        latest_orders.index[latest_orders["contract_end_date"] < as_of]
    )
    recently_expired_ids = set(
        latest_orders.index[
            (latest_orders["contract_end_date"] < as_of)
            & (latest_orders["contract_end_date"] >= as_of - pd.Timedelta(days=180))
        ]
    )
    onboarding_ids = set(
        latest_orders.index[
            latest_orders["order_date"] >= as_of - pd.Timedelta(days=30)
        ]
    )
    customer_ids = set(orders["lead_id"])

    open_opps = opportunities.loc[
        ~opportunities["stage"].isin({"Closed Won", "Closed Lost"})
    ]
    opportunity_ids = set(open_opps["lead_id"])
    enterprise_opp_ids = set(
        open_opps.loc[pd.to_numeric(open_opps["amount"]) >= 50000, "lead_id"]
    )
    assignments = []
    for _, lead in routed.iterrows():
        lead_id = lead["lead_id"]
        score = int(lead["score"])
        status = lead["lead_status"]
        company_size = lead["company_size"]
        stage = "Subscriber"
        team = "Marketing Nurture"
        reason = "New lead; nurture until qualification signals are observed."
        priority = "Low"

        if lead_id in service_ids:
            stage, team = "Service", "Service"
            reason = "High-severity open, pending, or escalated support ticket."
            priority = "High"
        elif lead_id in due_ids:
            stage, team = "Renewal", "Renewals"
            reason = "Subscription contract ends within the next 90 days."
            priority = "High" if lead_id in due_soon_ids else "Medium"
        elif lead_id in expired_ids:
            stage = "Lapsed Customer"
            if lead_id in recently_expired_ids:
                team, reason = "Win-back", "Most recent contract expired within 180 days."
            else:
                team, reason = "Reactivation", "Most recent contract expired more than 180 days ago."
            priority = "Medium" if lead_id in recently_expired_ids else "Low"
        elif lead_id in customer_ids and lead_id in onboarding_ids:
            stage, team = "Onboarding", "Customer Success"
            reason = "Order placed within the last 30 days."
            priority = "High"
        elif lead_id in customer_ids:
            stage, team = "Active Customer", "Account Management"
            reason = "Customer has an active contract outside the renewal window."
            priority = "Medium"
        elif lead_id in opportunity_ids:
            stage = "Opportunity"
            if lead_id in enterprise_opp_ids or (
                pd.notna(company_size) and company_size >= 1000
            ):
                team = "Enterprise Sales"
                reason = "Open opportunity with enterprise-sized company or value."
            else:
                team = "Inside Sales"
                reason = "Open opportunity requires sales follow-up."
            priority = "High" if score >= 60 else "Medium"
        elif status == "Disqualified":
            stage, team = "Disqualified", "Marketing Nurture"
            reason = "Lead is explicitly marked disqualified; retain for suppression/nurture rules."
        elif status == "Lost":
            stage, team = "Lost", "Win-back"
            reason = "Lead is explicitly marked lost and has no current customer contract."
            priority = "Medium"
        elif status == "Qualified" or score >= 60:
            stage = "SQL"
            if (pd.notna(company_size) and company_size >= 1000):
                team = "Enterprise Sales"
                reason = "Qualified or high-scoring lead at an enterprise-sized company."
            else:
                team = "Inside Sales"
                reason = "Lead status is qualified or reproducible score is at least 60."
            priority = "High" if score >= 80 else "Medium"
        elif score >= 30:
            stage, team = "MQL", "Marketing Nurture"
            reason = "Score of 30–59 indicates marketing-qualified engagement."
            priority = "Medium"
        elif (as_of - lead.created_date).days > 90:
            stage, team = "Dormant", "Reactivation"
            reason = "No higher-priority lifecycle signal and lead is older than 90 days."
            priority = "Low"
        assignments.append((stage, team, score, priority, reason))

    routed[route_columns] = pd.DataFrame(
        assignments, index=routed.index, columns=route_columns
    )
    return routed

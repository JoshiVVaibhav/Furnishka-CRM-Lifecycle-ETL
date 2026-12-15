"""A small, explainable lead score built from the available CRM extracts."""

import pandas as pd

ACTIVITY_POINTS = {
    "Demo_Request": 25,
    "Meeting": 15,
    "Call": 10,
    "Form_Submit": 10,
    "Web_Visit": 2,
    "Email_Open": 1,
}


def score_leads(
    leads: pd.DataFrame,
    activities: pd.DataFrame,
    opportunities: pd.DataFrame,
    as_of_date: str,
) -> pd.DataFrame:
    """Return one score per lead, capped at 100 and reproducible by as-of date."""
    scored = leads.copy()
    scored["score"] = 0

    size_points = pd.Series(0, index=scored.index, dtype="int64")
    size = pd.to_numeric(scored.get("company_size"), errors="coerce")
    size_points.loc[size >= 1000] = 20
    size_points.loc[(size >= 200) & (size < 1000)] = 10
    size_points.loc[(size >= 50) & (size < 200)] = 5
    scored["score"] += size_points

    if "industry" in scored:
        scored["score"] += scored["industry"].str.lower().eq("software").astype(int) * 8
    if "source" in scored:
        scored["score"] += scored["source"].str.lower().isin(
            {"referral", "partner"}
        ).astype(int) * 5

    cutoff = pd.Timestamp(as_of_date) - pd.Timedelta(days=30)
    recent = activities.loc[
        (activities["activity_date"] >= cutoff)
        & (activities["activity_date"] <= pd.Timestamp(as_of_date))
    ].copy()
    recent["points"] = recent["activity_type"].map(ACTIVITY_POINTS).fillna(0)
    activity_points = recent.groupby("lead_id")["points"].sum().clip(upper=40)
    scored["score"] += (
        scored["lead_id"].map(activity_points).fillna(0).astype("int64")
    )

    open_opportunities = opportunities.loc[
        ~opportunities["stage"].isin({"Closed Won", "Closed Lost"})
    ]
    open_ids = set(open_opportunities["lead_id"])
    scored["score"] += scored["lead_id"].isin(open_ids).astype(int) * 20
    scored["score"] = scored["score"].clip(upper=100).astype("int64")
    return scored

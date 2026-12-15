
"""Check the records and move invalid rows to quarantine."""

import logging
import re
import pandas as pd

from src.config import AS_OF_DATE

logger = logging.getLogger(__name__)

# Primary key for each dataset
PRIMARY_KEYS = {
    "leads": "lead_id",
    "activities": "activity_id",
    "opportunities": "opp_id",
    "orders": "order_id",
    "tickets": "ticket_id"
}

# Fields that cannot be empty
REQUIRED_FIELDS = {
    "leads": ["lead_id", "email", "created_date"],
    "activities": ["activity_id", "lead_id", "activity_date", "activity_type"],
    "opportunities": ["opp_id", "lead_id", "amount", "close_date", "stage"],
    "orders": ["order_id", "lead_id", "amount", "order_date", "contract_end_date"],
    "tickets": ["ticket_id", "lead_id", "opened_date", "status", "severity"]
}

# Date columns in each dataset
DATE_FIELDS = {
    "leads": ["created_date"],
    "activities": ["activity_date"],
    "opportunities": ["close_date"],
    "orders": ["order_date", "contract_end_date"],
    "tickets": ["opened_date"]
}

VALID_LEAD_STATUSES = {
    "New", "Working", "Qualified", "Converted", "Lost", "Disqualified"
}

VALID_ACTIVITY_TYPES = {
    "Web_Visit", "Email_Open", "Form_Submit",
    "Call", "Meeting", "Demo_Request"
}

VALID_OPPORTUNITY_STAGES = {
    "Qualification", "Proposal", "Negotiation",
    "Closed Won", "Closed Lost"
}

VALID_TICKET_STATUSES = {"Open", "Pending", "Escalated", "Closed"}
VALID_SEVERITIES = {"Low", "Medium", "High"}

PHONE_PATTERN = re.compile(r"^(?:\+?[1-9]\d{7,14})$")

NO_FUTURE_DATES = {
    ("leads", "created_date"),
    ("activities", "activity_date"),
    ("orders", "order_date"),
    ("tickets", "opened_date")
}


def is_missing(value):
    """Check whether a value is empty or missing."""
    if pd.isna(value):
        return True

    if str(value).strip() == "":
        return True

    return False


def is_valid_phone(phone):
    """Check whether a phone number is valid."""
    if is_missing(phone):
        return True

    return bool(PHONE_PATTERN.fullmatch(str(phone)))


def add_reason(reasons, row_index, reason):
    """Add an error reason to a row."""
    reasons.loc[row_index] += reason


def validate_data(data, as_of_date=AS_OF_DATE):
    """Validate all datasets and separate valid and invalid records."""

    clean_data = {}
    quarantine = []

    as_of = pd.Timestamp(as_of_date)
    valid_lead_ids = set()

    # Check leads first because other tables depend on lead IDs.
    dataset_names = ["leads"]

    for name in data:
        if name != "leads":
            dataset_names.append(name)

    for name in dataset_names:

        df = data[name].copy()

        # Store validation errors for each row.
        reasons = pd.Series("", index=df.index, dtype="string")

        # 1. Check required fields.
        for column in REQUIRED_FIELDS[name]:

            if column in df.columns:
                for index, value in df[column].items():

                    if is_missing(value):
                        add_reason(
                            reasons,
                            index,
                            f"Missing {column}; "
                        )

        # 2. Check duplicate primary keys.
        primary_key = PRIMARY_KEYS[name]

        keys = df[primary_key].astype("string").str.strip()
        duplicate_rows = keys.ne("") & keys.duplicated(keep="first")

        for index in df.index[duplicate_rows]:
            add_reason(reasons, index, f"Duplicate {primary_key}; ")

        # 3. Validate lead-specific fields.
        if name == "leads":

            for index, email in df["email"].items():

                email_pattern = (
                    r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@"
                    r"[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$"
                )

                if not re.fullmatch(email_pattern, str(email)):
                    add_reason(reasons, index, "Invalid email; ")

            if "phone" in df.columns:

                for index, phone in df["phone"].items():

                    if not is_valid_phone(phone):
                        add_reason(reasons, index, "Invalid phone; ")

            if "company_size" in df.columns:

                for index, size in df["company_size"].items():

                    if pd.notna(size):

                        if size < 0 or size % 1 != 0:
                            add_reason(
                                reasons, index, "Invalid company_size; "
                            )

                    elif "raw_company_size" in df.columns:

                        raw_size = df.loc[index, "raw_company_size"]

                        if not is_missing(raw_size):
                            add_reason(
                                reasons, index, "Invalid company_size; "
                            )

            if "lead_status" in df.columns:

                for index, status in df["lead_status"].items():

                    if status not in VALID_LEAD_STATUSES:
                        add_reason(
                            reasons, index, "Invalid lead_status; "
                        )

        # 4. Check date values.
        for column in DATE_FIELDS[name]:

            if column in df.columns:

                for index, date in df[column].items():

                    if pd.isna(date):
                        add_reason(
                            reasons, index, f"Invalid {column}; "
                        )

                    elif (name, column) in NO_FUTURE_DATES:

                        if date > as_of:
                            add_reason(
                                reasons, index, f"Future {column}; "
                            )

                    if (
                        name == "opportunities"
                        and column == "close_date"
                        and pd.notna(date)
                    ):

                        stage = df.loc[index, "stage"]

                        if stage in {"Closed Won", "Closed Lost"}:
                            if date > as_of:
                                add_reason(
                                    reasons, index, f"Future {column}; "
                                )

        # 5. Check order contract dates.
        if name == "orders":

            for index, row in df.iterrows():

                order_date = row["order_date"]
                contract_end = row["contract_end_date"]

                if pd.notna(order_date) and pd.notna(contract_end):

                    if contract_end < order_date:
                        add_reason(
                            reasons,
                            index,
                            "Invalid contract_end_date before order_date; "
                        )

        # 6. Check amount values.
        if "amount" in df.columns:

            for index, amount in df["amount"].items():

                if pd.isna(amount) or amount < 0:
                    add_reason(reasons, index, "Invalid amount; ")

        # 7. Check child records against valid leads.
        if name != "leads":

            for index, lead_id in df["lead_id"].items():

                if str(lead_id).strip() not in valid_lead_ids:
                    add_reason(
                        reasons,
                        index,
                        "Lead ID not found in valid leads; "
                    )

            if name == "activities":

                for index, activity_type in df["activity_type"].items():

                    if activity_type not in VALID_ACTIVITY_TYPES:
                        add_reason(
                            reasons, index, "Invalid activity_type; "
                        )

            elif name == "opportunities":

                for index, stage in df["stage"].items():

                    if stage not in VALID_OPPORTUNITY_STAGES:
                        add_reason(
                            reasons, index, "Invalid opportunity stage; "
                        )

            elif name == "tickets":

                for index, row in df.iterrows():

                    if row["status"] not in VALID_TICKET_STATUSES:
                        add_reason(
                            reasons, index, "Invalid ticket status; "
                        )

                    if row["severity"] not in VALID_SEVERITIES:
                        add_reason(
                            reasons, index, "Invalid ticket severity; "
                        )

        # 8. Separate valid and invalid records.
        invalid_rows = reasons != ""

        rejected = df.loc[invalid_rows].copy()

        if not rejected.empty:

            rejected["source_dataset"] = name

            rejected["quarantine_reason"] = (
                reasons.loc[invalid_rows].str.rstrip("; ")
            )

            quarantine.append(rejected)

        clean_data[name] = df.loc[~invalid_rows].copy()

        if name == "leads":

            valid_lead_ids = set(
                clean_data[name]["lead_id"].astype("string").str.strip()
            )

        logger.info(
            "%s: %d valid, %d quarantined",
            name,
            len(clean_data[name]),
            int(invalid_rows.sum())
        )

    # Combine all rejected records into one quarantine dataset.
    if quarantine:
        quarantine_data = pd.concat(
            quarantine,
            ignore_index=True,
            sort=False
        )
    else:
        quarantine_data = pd.DataFrame(
            columns=["source_dataset", "quarantine_reason"]
        )

    return clean_data, quarantine_data

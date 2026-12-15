
"""Clean and normalize the data from the CSV files."""

import re
import pandas as pd


# Date columns in each dataset
DATE_COLUMNS = {
    "leads": ["created_date"],
    "activities": ["activity_date"],
    "opportunities": ["close_date"],
    "orders": ["order_date", "contract_end_date"],
    "tickets": ["opened_date"]
}

# Amount columns
AMOUNT_COLUMNS = {
    "opportunities": ["amount"],
    "orders": ["amount"]
}

# Standard country names
COUNTRY_ALIASES = {
    "us": "United States",
    "usa": "United States",
    "united states": "United States",
    "u.s.": "United States",
    "in": "India",
    "india": "India",
    "uk": "United Kingdom",
    "u.k.": "United Kingdom",
    "united kingdom": "United Kingdom",
    "gb": "United Kingdom",
    "de": "Germany",
    "germany": "Germany",
    "uae": "United Arab Emirates",
    "united arab emirates": "United Arab Emirates"
}

# Standard lead status names
LEAD_STATUSES = {
    "new": "New",
    "working": "Working",
    "qualified": "Qualified",
    "converted": "Converted",
    "lost": "Lost",
    "disqualified": "Disqualified"
}


def clean_text(df):
    """Remove extra spaces from text columns."""

    df = df.copy()

    for column in df.columns:

        if (
            df[column].dtype == "object"
            or isinstance(df[column].dtype, pd.StringDtype)
        ):

            df[column] = df[column].apply(
                lambda value: value.strip()
                if isinstance(value, str) else value
            )

    return df


def clean_dates(df, date_columns):
    """Convert dates into a standard date format."""

    df = df.copy()

    for column in date_columns:

        if column in df.columns:

            values = df[column].astype("string").str.strip()

            # Identify dates written as YYYY-MM-DD
            iso_dates = values.str.fullmatch(
                r"\d{4}-\d{2}-\d{2}", na=False
            )

            parsed_dates = pd.Series(
                pd.NaT,
                index=df.index,
                dtype="datetime64[ns]"
            )

            # Convert ISO date values
            parsed_dates.loc[iso_dates] = pd.to_datetime(
                values.loc[iso_dates],
                format="%Y-%m-%d",
                errors="coerce"
            )

            # Convert other date formats
            parsed_dates.loc[~iso_dates] = pd.to_datetime(
                values.loc[~iso_dates],
                format="mixed",
                dayfirst=True,
                errors="coerce"
            )

            df[column] = parsed_dates

    return df


def clean_amounts(df, amount_columns):
    """Convert amount values into numbers."""

    df = df.copy()

    for column in amount_columns:

        if column in df.columns:

            values = df[column].astype("string").str.strip()

            # Remove dollar signs and commas
            values = values.str.replace("$", "", regex=False)
            values = values.str.replace(",", "", regex=False)

            df[column] = pd.to_numeric(
                values,
                errors="coerce"
            )

    return df


def normalize_phone(phone):
    """Remove spaces and special characters from phone numbers."""

    if not isinstance(phone, str):
        return phone

    phone = phone.strip()

    # Keep only digits
    digits = re.sub(r"\D", "", phone)

    if digits == "":
        return phone

    # Preserve the leading plus sign
    if phone.startswith("+"):
        return "+" + digits

    return digits


def transform_data(data):
    """Clean datasets and preserve the original source values."""

    transformed_data = {}

    for name, source_df in data.items():

        # Save the original data before making changes
        original_data = source_df.copy()

        # Work on a separate copy
        df = source_df.copy()

        # Clean text columns
        df = clean_text(df)

        # Clean date columns
        date_columns = DATE_COLUMNS.get(name, [])
        df = clean_dates(df, date_columns)

        # Clean amount columns
        amount_columns = AMOUNT_COLUMNS.get(name, [])
        df = clean_amounts(df, amount_columns)

        # Additional cleaning for leads
        if name == "leads":

            # Convert email addresses to lowercase
            if "email" in df.columns:
                df["email"] = (
                    df["email"].astype("string").str.lower()
                )

            # Clean phone numbers
            if "phone" in df.columns:
                df["phone"] = (
                    df["phone"].apply(normalize_phone).astype("string")
                )

            # Standardize country names
            if "country" in df.columns:

                df["country"] = df["country"].apply(
                    lambda value: COUNTRY_ALIASES.get(
                        str(value).strip().lower(), value
                    )
                )

            # Standardize lead statuses
            if "lead_status" in df.columns:

                df["lead_status"] = df["lead_status"].apply(
                    lambda value: LEAD_STATUSES.get(
                        str(value).strip().lower(),
                        str(value).strip().title()
                    )
                )

            # Convert company size into numbers
            if "company_size" in df.columns:

                df["company_size"] = pd.to_numeric(
                    df["company_size"],
                    errors="coerce"
                )

        # Standardize capitalization of common text fields
        text_columns = [
            "stage",
            "activity_type",
            "status",
            "severity",
            "source",
            "industry"
        ]

        for column in text_columns:

            if column in df.columns:

                df[column] = (
                    df[column]
                    .astype("string")
                    .str.strip()
                    .str.title()
                )

        # Add original values after cleaning.
        # This keeps the raw columns unchanged.
        for column in original_data.columns:
            df["raw_" + column] = original_data[column]

        transformed_data[name] = df

    return transformed_data


if __name__ == "__main__":

    import logging
    from src.extract import extract_data

    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s %(message)s"
    )

    # Extract CSV files
    raw_data = extract_data()

    # Transform the extracted data
    cleaned_data = transform_data(raw_data)

    print("\nData transformation completed successfully!")

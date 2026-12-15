"""SQLite snapshot loading, work queues and SQL analytics results."""

import logging
import sqlite3
from pathlib import Path

import pandas as pd

from src.config import ANALYTICS_SQL_PATH, DATABASE_PATH, OUTPUT_DIR

logger = logging.getLogger(__name__)

SCHEMA = """
CREATE TABLE IF NOT EXISTS leads (
    lead_id TEXT PRIMARY KEY,
    first_name TEXT,
    last_name TEXT,
    email TEXT NOT NULL,
    phone TEXT,
    company TEXT,
    company_size INTEGER,
    industry TEXT,
    country TEXT,
    source TEXT,
    lead_status TEXT,
    created_date DATE NOT NULL,
    owner TEXT,
    score INTEGER NOT NULL,
    lifecycle_stage TEXT NOT NULL,
    team TEXT NOT NULL,
    priority TEXT NOT NULL,
    routing_reason TEXT NOT NULL,
    rules_version TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS activities (
    activity_id TEXT PRIMARY KEY,
    lead_id TEXT NOT NULL REFERENCES leads(lead_id),
    activity_type TEXT NOT NULL,
    activity_date DATE NOT NULL
);
CREATE TABLE IF NOT EXISTS opportunities (
    opp_id TEXT PRIMARY KEY,
    lead_id TEXT NOT NULL REFERENCES leads(lead_id),
    stage TEXT NOT NULL,
    amount REAL NOT NULL,
    close_date DATE NOT NULL
);
CREATE TABLE IF NOT EXISTS orders (
    order_id TEXT PRIMARY KEY,
    lead_id TEXT NOT NULL REFERENCES leads(lead_id),
    order_date DATE NOT NULL,
    amount REAL NOT NULL,
    contract_end_date DATE NOT NULL
);
CREATE TABLE IF NOT EXISTS tickets (
    ticket_id TEXT PRIMARY KEY,
    lead_id TEXT NOT NULL REFERENCES leads(lead_id),
    opened_date DATE NOT NULL,
    status TEXT NOT NULL,
    severity TEXT NOT NULL
);
"""

TABLE_COLUMNS = {
    "leads": [
        "lead_id", "first_name", "last_name", "email", "phone", "company",
        "company_size", "industry", "country", "source", "lead_status",
        "created_date", "owner", "score", "lifecycle_stage", "team",
        "priority", "routing_reason", "rules_version",
    ],
    "activities": ["activity_id", "lead_id", "activity_type", "activity_date"],
    "opportunities": ["opp_id", "lead_id", "stage", "amount", "close_date"],
    "orders": ["order_id", "lead_id", "order_date", "amount", "contract_end_date"],
    "tickets": ["ticket_id", "lead_id", "opened_date", "status", "severity"],
}


def _database_value(value):
    # SQLite cannot store Pandas' missing-value or date objects directly.
    if pd.isna(value):
        return None
    if isinstance(value, pd.Timestamp):
        return value.strftime("%Y-%m-%d")
    if hasattr(value, "item"):
        return value.item()
    return value


def load_database(
    data: dict[str, pd.DataFrame],
    db_path=DATABASE_PATH,
    rules_version: str = "1.0",
) -> dict[str, int]:
    """Replace the current snapshot inside one transaction, preserving FKs."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.executescript(SCHEMA)
        with connection:
            for table in ("tickets", "orders", "opportunities", "activities", "leads"):
                connection.execute(f"DELETE FROM {table}")

            leads = data["leads"].copy()
            leads["rules_version"] = rules_version
            # Insert parent leads before child records to satisfy the foreign keys.
            for table, columns in TABLE_COLUMNS.items():
                frame = leads if table == "leads" else data[table]
                selected = frame[columns].copy()
                selected = selected.astype(object).where(pd.notna(selected), None)
                placeholders = ", ".join("?" for _ in columns)
                column_sql = ", ".join(columns)
                values = []
                for _, row in selected.iterrows():
                    row_values = []
                    for value in row:
                        row_values.append(_database_value(value))
                    values.append(tuple(row_values))
                connection.executemany(
                    f"INSERT INTO {table} ({column_sql}) VALUES ({placeholders})",
                    values,
                )
        counts = {
            table: connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            for table in TABLE_COLUMNS
        }
        violations = connection.execute("PRAGMA foreign_key_check").fetchall()
        if violations:
            raise sqlite3.IntegrityError(f"Foreign-key violations: {violations}")
        logger.info("Database loaded row counts: %s", counts)
        return counts
    finally:
        connection.close()


def write_team_queues(
    leads: pd.DataFrame, output_dir
) -> dict[str, int]:
    """Write one CSV per team, including empty queues for zero-work teams."""
    from src.routing import TEAMS

    queue_dir = Path(output_dir) / "team_queues"
    queue_dir.mkdir(parents=True, exist_ok=True)
    columns = [
        "lead_id", "lifecycle_stage", "team", "score", "priority", "routing_reason"
    ]
    counts = {}
    for team in TEAMS:
        filename = team.lower().replace(" ", "_").replace("-", "_") + ".csv"
        queue = leads.loc[leads["team"].eq(team), columns].copy()
        queue["_priority_order"] = queue["priority"].map(
            {"High": 0, "Medium": 1, "Low": 2}
        )
        queue = queue.sort_values(
            ["_priority_order", "score", "lead_id"],
            ascending=[True, False, True],
            kind="stable",
        )[columns]
        queue.to_csv(queue_dir / filename, index=False)
        counts[team] = len(queue)
    if sum(counts.values()) != len(leads):
        raise ValueError("Each valid lead must appear in exactly one team queue.")
    return counts


def write_analytics(
    db_path,
    output_dir,
    sql_path=ANALYTICS_SQL_PATH,
) -> dict[str, pd.DataFrame]:
    """Execute named SQL statements and persist each result as a sample CSV."""
    sql_text = Path(sql_path).read_text(encoding="utf-8")
    queries = {}
    query_name = None
    query_lines = []

    for line in sql_text.splitlines():
        line = line.strip()
        if line.lower().startswith("-- query:"):
            if query_name is not None:
                queries[query_name] = "\n".join(query_lines)
            query_name = line.split(":", 1)[1].strip()
            query_lines = []
        elif query_name is not None and line and not line.startswith("--"):
            query_lines.append(line)

    if query_name is not None:
        queries[query_name] = "\n".join(query_lines)

    if not queries:
        raise ValueError(f"No named analytics queries found in {sql_path}")

    result_dir = Path(output_dir) / "analytics_results"
    result_dir.mkdir(parents=True, exist_ok=True)
    results = {}
    with sqlite3.connect(db_path) as connection:
        for name, statement in queries.items():
            if not statement:
                raise ValueError(f"Analytics query {name} is empty.")
            result = pd.read_sql_query(statement, connection)
            result.to_csv(result_dir / f"{name}.csv", index=False)
            results[name] = result
    return results
